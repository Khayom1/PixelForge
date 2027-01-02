"""Animation-specific exact-ID metadata revision and acceptance evidence."""

from __future__ import annotations

import copy
import io
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from pixelforge import animation_handoff as ah
from pixelforge import animation_handoff_diff as diff

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "docs" / "animation-handoff-example.json"
MARK = "/private/raw-report/secret_<img>"


def example():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def first(raw):
    return raw["assets"][0]


def pair(before, after):
    return {"schema": diff.INPUT_SCHEMA, "before": before, "after": after}


def result(before, after):
    old, new = copy.deepcopy(before), copy.deepcopy(after)
    output = diff.compare_handoffs(before, after)
    assert before == old and after == new
    assert output == diff.compare_handoffs(before, after)
    assert output["schema"] == diff.OUTPUT_SCHEMA
    return output


def item(records, ident):
    return next(a for a in records if a["id"] == ident)


def cli(tmp_path, raw, *flags):
    return subprocess.run(
        [sys.executable, "-B", "-m", "pixelforge.animation_handoff_diff", "--stdin", *flags],
        cwd=tmp_path, input=raw if isinstance(raw, bytes) else json.dumps(raw).encode(),
        capture_output=True, check=False, timeout=10,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONDONTWRITEBYTECODE": "1",
             "PIXELFORGE_BASE_URL": "https://not-approved.invalid", "PIXELFORGE_MODEL": MARK,
             "PIXELFORGE_API_KEY": MARK, "PIXELFORGE_TIMEOUT": "invalid", "PYTHONIOENCODING": "ascii"},
    )


def test_identical_complete_metadata_no_change_or_false_acceptance():
    raw = example()
    r = result(raw, raw)
    assert r["comparison_status"] == "compared"
    assert r["before_status"] == r["after_status"] == "consistent"
    assert r["issue_counts"] == []
    assert r["counts"]["assets"]["unchanged"] == 1
    assert r["counts"]["frames"]["unchanged"] == 3
    assert r["counts"]["clips"]["unchanged"] == 2
    assert r["counts"]["transitions"]["unchanged"] == 3
    assert all(x["declared_cycle_change"] == "same" for x in r["assets"][0]["clips"])
    assert r["acceptance"] == {
        "asset_files": "not_read", "permission": "not_verified", "rendering": "not_run",
        "gameplay": "not_run", "device": "not_run",
    }
    assert not any(q["before"] or q["after"] for q in r["uncompared_children"].values())
    md = diff.format_diff_markdown(raw, raw)
    assert "No matched asset metadata changes" in md
    assert "Neither source contract reports open metadata issues." in md


def test_sheet_rect_anchor_collision_and_source_precise_fields():
    a, b = example(), example()
    x = first(b)
    x["source"] = {"kind": "authorized", "permission_confirmed": True}
    x["sheet"]["width"] = 64
    f = x["frames"][1]
    f["rect"]["x"] = 48
    f["anchor"]["x"] = 4
    f["collision"]["x"] = 1
    r = result(a,b)
    asset = r["assets"][0]
    assert asset["state"] == "changed"
    assert asset["changed_fields"] == ["source", "sheet"]
    frame = item(asset["frames"], "idle_b")
    assert frame["state"] == "changed"
    assert frame["changed_fields"] == ["rect", "anchor", "collision"]
    assert frame["changed_values"] == {
        key: {"before": first(a)["frames"][1][key], "after": first(b)["frames"][1][key]}
        for key in ("rect", "anchor", "collision")
    }
    assert asset["changed_values"] == {
        "source": {"before": first(a)["source"], "after": first(b)["source"]},
        "sheet": {"before": first(a)["sheet"], "after": first(b)["sheet"]},
    }
    assert item(asset["frames"], "idle_a")["state"] == "unchanged"
    assert r["counts"]["frames"]["changed"] == 1
    assert r["after_status"] == "inconsistent"  # deliberate stable-anchor/collision policy break
    assert any(i["code"]=="anchor_varies" and i["count_change"]=="more" for i in r["issue_counts"])


def test_reordered_alias_frames_and_clip_review_order_vs_sequence():
    a = example()
    f = copy.deepcopy(first(a)["frames"][0])
    f["id"] = "alias_a"
    first(a)["frames"].append(f)  # exact rectangle aliases intentionally allowed
    b = copy.deepcopy(a)
    x = first(b)
    x["frames"] = list(reversed(x["frames"]))
    x["clips"] = list(reversed(x["clips"]))
    item(x["clips"], "idle")["frames"] = ["idle_b", "alias_a"]
    r = result(a,b)
    assert r["after_status"] == "consistent"
    asset = r["assets"][0]
    assert asset["frame_order"] == asset["clip_order"] == "changed_relative_order"
    assert asset["state"] == "changed"
    assert all(f["state"] == "unchanged" for f in asset["frames"])
    alias = item(asset["frames"], "alias_a")
    assert alias["before_positions"] == [4] and alias["after_positions"] == [1]
    clip = item(asset["clips"], "idle")
    assert clip["changed_fields"] == ["frames"] and clip["declared_cycle_change"] == "same"


@pytest.mark.parametrize(("fps","expected"), [(24,"shorter"),(6,"longer"),(12,"same")])
def test_exact_rational_cycle_change_without_float_rounding(fps, expected):
    a,b=example(),example()
    first(b)["clips"][0]["timing"]["value"]=fps
    clip=item(result(a,b)["assets"][0]["clips"],"idle")
    assert clip["declared_cycle_change"] == expected


def test_equivalent_declared_cycle_different_timing_form_and_sequence():
    a,b=example(),example()
    first(a)["clips"][0]["timing"]={"kind":"fps","value":10}  # two frames = 200 ms
    first(b)["clips"][0]["timing"]={"kind":"durations_ms","values":[95,105]}
    first(b)["clips"][0]["frames"]=["idle_b","idle_a"]
    clip=item(result(a,b)["assets"][0]["clips"],"idle")
    assert clip["state"]=="changed" and clip["changed_fields"]==["frames","timing"]
    assert clip["declared_cycle_change"]=="same"
    assert clip["declared_cycle_before"] == clip["declared_cycle_after"] == {
        "numerator_ms": 200, "denominator": 1
    }
    assert clip["changed_values"]["timing"]["before"]["kind"] == "fps"
    assert clip["changed_values"]["timing"]["after"]["values"] == [95,105]
    # More repeated entries with proportionally increased FPS also preserve a cycle.
    first(b)["clips"][0]["frames"]=["idle_a","idle_b","idle_a","idle_b"]
    first(b)["clips"][0]["timing"]={"kind":"fps","value":20}
    assert item(result(a,b)["assets"][0]["clips"],"idle")["declared_cycle_change"]=="same"


@pytest.mark.parametrize("change", ["missing_ref","unknown_timing","mismatched_duration","empty"])
def test_unresolved_or_unavailable_cycle_not_comparable(change):
    a,b=example(),example()
    c=first(b)["clips"][0]
    if change=="missing_ref":
        c["frames"]=["idle_a","not_known"]
    elif change=="unknown_timing":
        c["timing"]=None
    elif change=="mismatched_duration":
        c["timing"]={"kind":"durations_ms","values":[20]}
    else:
        c["frames"]=[]
    r=result(a,b)
    assert item(r["assets"][0]["clips"],"idle")["declared_cycle_change"]=="not_comparable"
    assert r["after_status"]!="consistent"


def test_clip_policy_changes_independent_of_declared_time():
    a,b=example(),example()
    c=first(b)["clips"][1]
    c.update(playback="loop",completion="none",anchor_policy="variable",
             collision_policy="variable",restart="on_state_enter",interruption="not_applicable")
    first(b)["transitions"]=[t for t in first(b)["transitions"] if t["trigger"]!="completion"]
    r=result(a,b)
    clip=item(r["assets"][0]["clips"],"action")
    assert clip["changed_fields"]==[
        "playback","completion","anchor_policy","collision_policy","restart","interruption"
    ]
    assert clip["declared_cycle_change"]=="same"
    assert r["counts"]["transitions"]["removed"]==1


def test_added_removed_asset_and_frame_no_rename_inference():
    a,b=example(),example()
    first(b)["id"]="replacement"
    r=result(a,b)
    assert [x["state"] for x in r["assets"]]==["removed","added"]
    assert r["counts"]["frames"]["removed"]==3 and r["counts"]["frames"]["added"]==3
    assert r["counts"]["clips"]["removed"]==2 and r["counts"]["clips"]["added"]==2
    assert r["asset_order"]=="not_applicable"
    b=example()
    first(b)["frames"][1]["id"]="renamed_frame"
    for c in first(b)["clips"]:
        c["frames"]=["renamed_frame" if f=="idle_b" else f for f in c["frames"]]
    asset=result(a,b)["assets"][0]
    assert item(asset["frames"],"idle_b")["state"]=="removed"
    added = item(asset["frames"],"renamed_frame")
    removed = item(asset["frames"],"idle_b")
    assert added["state"]=="added"
    assert added["changed_values"] is None and added["unpaired_metadata"]["before"] is None
    assert added["unpaired_metadata"]["after"]["id"]=="renamed_frame"
    assert removed["unpaired_metadata"]["before"]["id"]=="idle_b"
    assert removed["unpaired_metadata"]["after"] is None
    assert asset["frame_order"]=="same_relative_order"
    assert all(c["state"]=="changed" for c in asset["clips"])


def test_relative_asset_order_ignores_add_remove_but_reports_shared_reorder():
    a=example()
    for name in ("other","third"):
        new=copy.deepcopy(first(a))
        new["id"]=name
        a["assets"].append(new)
    b=copy.deepcopy(a)
    b["assets"]=[b["assets"][1],b["assets"][0]]  # third removed, remaining swapped
    r=result(a,b)
    assert r["asset_order"]=="changed_relative_order"
    assert r["counts"]["assets"]["removed"]==1 and r["counts"]["assets"]["unchanged"]==2


def test_duplicate_asset_identity_keeps_counts_but_never_matches_children():
    a,b=example(),example()
    b["assets"].append(copy.deepcopy(first(b)))
    r=result(a,b)
    assert r["comparison_status"]=="alignment_limited"
    group=r["assets"][0]
    assert group["state"]=="ambiguous"
    assert group["before_positions"]==[1] and group["after_positions"]==[1,2]
    assert group["child_comparison"]=="unavailable_duplicate_asset_id"
    assert group["frames"]==group["clips"]==group["transitions"]==[]
    assert r["uncompared_children"]=={
        "frames":{"before":3,"after":6},"clips":{"before":2,"after":4},"transitions":{"before":3,"after":6}
    }
    assert r["counts"]["frames"]["unchanged"]==0


def test_duplicate_child_identical_metadata_is_limited_not_false_change():
    a=example()
    first(a)["frames"].append(copy.deepcopy(first(a)["frames"][0]))
    first(a)["clips"].append(copy.deepcopy(first(a)["clips"][0]))
    r=result(a,copy.deepcopy(a))
    asset=r["assets"][0]
    assert r["comparison_status"]=="alignment_limited"
    assert asset["state"]=="alignment_limited"
    assert asset["child_comparison"]=="metadata_alignment_limited"
    assert r["counts"]["assets"]["changed"]==0
    frame=item(asset["frames"],"idle_a")
    assert frame["state"]=="ambiguous" and frame["changed_fields"] is None
    assert frame["before_positions"]==frame["after_positions"]==[1,4]
    assert frame["changed_values"] is None and frame["unpaired_metadata"] is None
    clip=item(asset["clips"],"idle")
    assert clip["state"]=="ambiguous" and clip["declared_cycle_change"]=="not_comparable"


def test_duplicate_child_and_real_other_change_distinguished():
    a=example()
    first(a)["frames"].append(copy.deepcopy(first(a)["frames"][0]))
    b=copy.deepcopy(a)
    first(b)["sheet"]["width"]=64
    r=result(a,b)
    asset=r["assets"][0]
    assert asset["state"]=="changed" and asset["changed_fields"]==["sheet"]
    assert asset["child_comparison"]=="metadata_alignment_limited"


def test_transition_edges_multiset_count_vs_added_removed():
    a,b=example(),example()
    x=first(b)
    x["transitions"].append(copy.deepcopy(x["transitions"][0]))
    x["transitions"].pop(1) # completion removed
    x["transitions"].append({"from":"idle","to":"idle","trigger":"input"})
    r=result(a,b)
    assert r["counts"]["transitions"]=={"unchanged":1,"count_changed":1,"added":1,"removed":1}
    changed=next(t for t in r["assets"][0]["transitions"] if t["state"]=="count_changed")
    assert changed["before_count"]==1 and changed["after_count"]==2
    assert r["after_status"]=="inconsistent"


def test_issue_category_deltas_not_identity_or_technical_acceptance():
    a,b=example(),example()
    first(a)["source"]={"kind":"undecided","permission_confirmed":None}
    first(b)["frames"][0]["anchor"]=None
    r=result(a,b)
    assert r["before_status"]==r["after_status"]=="needs_decisions"
    c={i["code"]:i for i in r["issue_counts"]}
    assert c["source_undecided"]["count_change"]=="fewer"
    assert c["anchor_undecided"]["count_change"]=="more"
    assert "issue_counts_not_same_problem_identity" in r["caveats"]


def test_output_isolated_from_original_input():
    a,b=example(),example()
    x=result(a,b)
    x["assets"][0]["frames"][0]["before_positions"].append(5)
    x["before_summary"]["asset_count"]=100
    assert first(a)["frames"][0]["id"]=="idle_a"
    assert result(a,b)["before_summary"]["asset_count"]==1


@pytest.mark.parametrize("side,location,value", [
    ("before",("schema",),"unknown"),
    ("after",("assets",0,"id"),MARK),
    ("before",("assets",0,"clips",0,"timing","value"),False),
    ("after",("assets",0,"frames",0,"anchor","x"),-1),
])
def test_invalid_either_side_prevents_partial_comparison(side,location,value):
    a,b=example(),example()
    x=a if side=="before" else b
    for k in location[:-1]:
        x=x[k]
    x[location[-1]]=value
    with pytest.raises(ah.HandoffInputError) as err:
        diff.compare_handoffs(a,b)
    assert MARK not in str(err.value)


def test_markdown_is_ascii_clear_and_no_completed_acceptance():
    a,b=example(),example()
    first(b)["sheet"]["width"]=64
    first(b)["clips"][0]["timing"]["value"]=24
    text=diff.format_diff_markdown(a,b)
    assert text.isascii() and text==diff.format_diff_markdown(a,b)
    assert "`player` - changed" in text
    assert "Asset fields: sheet" in text
    assert "declared cycle: shorter" in text
    assert "No asset file, permission, actual animation or game tested." in text
    assert text.count("- [ ]")==3 and "- [x]" not in text


def test_cli_actual_roundtrip_example_reorder_invalid_unknown_and_ascii(tmp_path):
    marker=tmp_path/"private-project.txt";marker.write_text(MARK)
    a,b=example(),example()
    first(b)["clips"][0]["timing"]["value"]=24
    p=cli(tmp_path,pair(a,b))
    assert p.returncode==0 and not p.stderr and json.loads(p.stdout)==result(a,b)
    md=cli(tmp_path,pair(a,b),"--format","markdown")
    assert md.returncode==0 and md.stdout.decode()==diff.format_diff_markdown(a,b)
    b=example();first(b)["sheet"]=None
    review=cli(tmp_path,pair(a,b))
    assert review.returncode==1 and not review.stderr
    assert json.loads(review.stdout)["after_status"]=="needs_decisions"
    invalid=pair(a,b);invalid["private"]=MARK
    failed=cli(tmp_path,invalid)
    assert failed.returncode==2 and failed.stdout==b"" and MARK.encode() not in failed.stderr
    # A duplicate-key pair object must not be collapsed by a JSON decoder.
    dup=b'{"schema":"'+diff.INPUT_SCHEMA.encode()+b'","before":{},"before":{},"after":{}}'
    failed=cli(tmp_path,dup)
    assert failed.returncode==2 and b"duplicate" in failed.stderr and not failed.stdout
    too_big=cli(tmp_path,b" "*(ah.MAX_INPUT_BYTES+1))
    assert too_big.returncode==2 and b"128 KiB" in too_big.stderr and not too_big.stdout
    assert list(tmp_path.iterdir())==[marker] and marker.read_text()==MARK


def test_cli_alignment_limited_even_if_after_consistent(tmp_path):
    a,b=example(),example()
    a["assets"].append(copy.deepcopy(first(a)))
    p=cli(tmp_path,pair(a,b))
    assert p.returncode==1
    r=json.loads(p.stdout)
    assert r["comparison_status"]=="alignment_limited" and r["after_status"]=="consistent"


def test_cli_native_network_never_reached(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Metadata diff attempted native/provider work")
    monkeypatch.setattr(socket,"socket",deny)
    monkeypatch.setattr(socket,"getaddrinfo",deny)
    monkeypatch.setattr(subprocess,"Popen",deny)
    monkeypatch.setattr(sys,"stdin",io.TextIOWrapper(io.BytesIO(json.dumps(pair(example(),example())).encode()),encoding="ascii"))
    output,error=io.StringIO(),io.StringIO()
    monkeypatch.setattr(sys,"stdout",output)
    monkeypatch.setattr(sys,"stderr",error)
    assert diff.main(["--stdin"])==0
    assert json.loads(output.getvalue())["comparison_status"]=="compared" and error.getvalue()==""


@pytest.mark.skipif(not Path("/dev/full").exists(), reason="platform has no failing output sink")
def test_actual_output_failure_fixed_code(tmp_path):
    env={**os.environ,"PYTHONPATH":str(ROOT/"src"),"PYTHONDONTWRITEBYTECODE":"1"}
    with Path("/dev/full").open("wb") as sink:
        r=subprocess.run([sys.executable,"-B","-m","pixelforge.animation_handoff_diff","--stdin"],
            cwd=tmp_path,env=env,input=json.dumps(pair(example(),example())).encode(),
            stdout=sink,stderr=subprocess.PIPE,check=False,timeout=10)
    assert r.returncode==2
    assert r.stderr==b"PixelForge animation handoff diff: Could not write the complete animation handoff result.\n"



def test_explicit_unknown_to_known_not_defaulted():
    before,after=example(),example()
    first(before)["frames"][0]["rect"]=None
    first(before)["clips"][0]["timing"]=None
    r=result(before,after)["assets"][0]
    frame=item(r["frames"],"idle_a")
    assert frame["changed_values"]["rect"]["before"] is None
    assert frame["changed_values"]["rect"]["after"]=={"x":0,"y":0,"width":16,"height":16}
    clip=item(r["clips"],"idle")
    assert clip["declared_cycle_before"] is None
    assert clip["declared_cycle_after"]=={"numerator_ms":500,"denominator":3}
    assert clip["declared_cycle_change"]=="not_comparable"


def test_equal_issue_count_different_frame_is_not_same_issue():
    a,b=example(),example()
    first(a)["frames"][0]["anchor"]=None
    first(b)["frames"][1]["anchor"]=None
    r=result(a,b)
    issue=next(i for i in r["issue_counts"] if i["code"]=="anchor_undecided")
    assert issue["before"]==issue["after"]==1 and issue["count_change"]=="same"
    assert r["counts"]["frames"]["changed"]==2
    assert "issue_counts_not_same_problem_identity" in r["caveats"]


def test_exact_delta_values_copied_not_mutating_input():
    a,b=example(),example()
    first(b)["clips"][0]["frames"].reverse()
    first(b)["frames"][0]["rect"]["x"]=1
    r=result(a,b)["assets"][0]
    item(r["frames"],"idle_a")["changed_values"]["rect"]["after"]["x"]=777
    item(r["clips"],"idle")["changed_values"]["frames"]["after"].append("not_real")
    assert first(b)["frames"][0]["rect"]["x"]==1
    assert first(b)["clips"][0]["frames"]==["idle_b","idle_a"]


def test_documented_example_actual_cli_and_exact_delta(tmp_path):
    example_pair=json.loads((ROOT/"docs"/"animation-handoff-diff-example.json").read_text())
    p=cli(tmp_path,example_pair)
    assert p.returncode==0 and not p.stderr
    r=json.loads(p.stdout);assert r["before_status"]==r["after_status"]=="consistent"
    a=r["assets"][0]
    assert a["frame_order"]=="changed_relative_order"
    assert item(a["frames"],"action_a")["changed_values"]["rect"]["after"]["x"]==48
    assert item(a["clips"],"idle")["declared_cycle_change"]=="longer"
    assert item(a["clips"],"action")["declared_cycle_change"]=="same"
    assert r["counts"]["transitions"]["removed"]==1
