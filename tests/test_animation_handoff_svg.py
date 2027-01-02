"""Artist schematic tests against real validated metadata; no asset pixels/browser."""

from __future__ import annotations

import copy
import io
import itertools
import json
import os
import socket
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from pixelforge import animation_handoff as ah
from pixelforge import animation_handoff_svg as svg

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "docs" / "animation-handoff-example.json"
NS = {"s": "http://www.w3.org/2000/svg"}
MARK = "</text><script>private</script>/path"


def example():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def asset(raw):
    return raw["assets"][0]


def parsed(raw, **kwargs):
    before = copy.deepcopy(raw)
    a = svg.build_schematic(raw, **kwargs)
    assert raw == before
    assert a == svg.build_schematic(raw, **kwargs)
    assert a.svg.isascii()
    return a, ET.fromstring(a.svg)


def text(root):
    return " ".join(root.itertext())


def tags(root):
    return {e.tag.split("}")[-1] for e in root.iter()}


def no_external(root):
    for e in root.iter():
        for key,val in e.attrib.items():
            assert not key.lower().startswith("on")
            if "url(" in val:
                assert val=="url(#diagram-sheet-clip)"
            assert "javascript:" not in val and "https:" not in val
            assert "href" not in key.lower()
    assert tags(root) <= {
        "svg","title","desc","rect","text","g","line","circle","defs","clipPath",
    }


@pytest.mark.parametrize("theme", ["light","dark"])
def test_svg_example_accessible_static_and_deterministic(theme):
    a,r = parsed(example(),theme=theme)
    assert a.metadata_status=="consistent" and a.asset_id=="player"
    assert a.page==a.page_count==1
    assert r.tag=="{http://www.w3.org/2000/svg}svg"
    assert r.attrib["role"]=="img"
    assert r.attrib["aria-labelledby"]=="diagram-title diagram-desc"
    assert r.find("s:title",NS).attrib["id"]=="diagram-title"
    assert r.find("s:desc",NS).attrib["id"]=="diagram-desc"
    assert "No actual image, sprite pixels" in text(r)
    assert "METADATA ONLY" in text(r)
    assert "No open issues recorded" in text(r)
    assert "500/3 ms" in text(r) and "235 ms" in text(r)
    assert "No actual sprite image or game scene" in text(r)
    assert len(a.svg.encode("utf-8")) < svg.MAX_SVG_BYTES
    assert int(r.attrib["height"]) <= svg.MAX_HEIGHT
    no_external(r)


def test_true_sheet_proportions_frame_boxes_anchor_and_collision_markers():
    _,r=parsed(example())
    sheet=r.find(".//s:rect[@data-sheet='declared']",NS)
    assert sheet is not None
    x,y,w,h=map(float,[sheet.attrib[k] for k in ("x","y","width","height")])
    assert w/h==pytest.approx(3,rel=1e-5)
    groups=r.findall(".//s:g[@data-frame-ordinal]",NS)
    assert len(groups)==3
    for i,g in enumerate(groups):
        q=g.find("s:rect[@data-rect='source']",NS)
        scale=w/48
        assert float(q.attrib["x"])==pytest.approx(x+i*16*scale,abs=1e-5)
        assert float(q.attrib["y"])==pytest.approx(y,abs=1e-5)
        assert float(q.attrib["width"])==pytest.approx(16*scale,abs=1e-5)
        assert float(q.attrib["height"])==pytest.approx(16*scale,abs=1e-5)
        anchor=g.find("s:circle[@data-marker='anchor']",NS)
        assert float(anchor.attrib["cx"])==pytest.approx(x+(i*16+8)*scale,abs=1e-5)
        assert float(anchor.attrib["cy"])==pytest.approx(y+16*scale,abs=1e-5)
        collision=g.find("s:rect[@data-marker='collision']",NS)
        assert float(collision.attrib["x"])==pytest.approx(x+(i*16+2)*scale,abs=1e-5)
        assert float(collision.attrib["width"])==pytest.approx(12*scale,abs=1e-5)
        assert f"F{i+1:03}" in text(g.find("s:title",NS))


def test_timeline_exact_declared_ratios_fps_vs_durations():
    _,r=parsed(example())
    groups=r.findall(".//s:g[@data-clip-ordinal]",NS)
    assert len(groups)==2
    first,second=groups
    assert first.attrib["data-timing-mode"]==second.attrib["data-timing-mode"]=="duration"
    one=first.findall("s:rect[@data-entry]",NS)
    two=second.findall("s:rect[@data-entry]",NS)
    assert len(one)==2 and len(two)==3
    assert float(one[0].attrib["width"]) == pytest.approx(float(one[1].attrib["width"]))
    vals=[float(x.attrib["width"]) for x in two]
    total=sum(vals)
    assert vals[0]/total==pytest.approx(70/235,abs=1e-7)
    assert vals[1]/total==pytest.approx(95/235,abs=1e-7)
    for left,right in itertools.pairwise(two):
        assert float(left.attrib["x"])+float(left.attrib["width"])==pytest.approx(float(right.attrib["x"]),abs=1e-5)
    assert "70 declared ms" in text(two[0])
    assert "95 declared ms" in text(two[1])


@pytest.mark.parametrize("unknown", ["null","mismatch","unresolved","empty"])
def test_unresolved_and_order_only_do_not_invent_timing(unknown):
    raw=example()
    clip=asset(raw)["clips"][0]
    if unknown=="null":
        clip["timing"]=None
    elif unknown=="mismatch":
        clip["timing"]={"kind":"durations_ms","values":[100]}
    elif unknown=="unresolved":
        clip["frames"][0]="unlisted"
    else:
        clip["frames"]=[]
    a,r=parsed(raw)
    assert a.metadata_status!="consistent"
    g=r.find(".//s:g[@data-clip-ordinal='1']",NS)
    if unknown in ("null","mismatch"):
        assert g.attrib["data-timing-mode"]=="order_only"
        assert "do not imply equal time" in text(g)
    elif unknown=="unresolved":
        assert "unavailable (unresolved sequence)" in text(g)
        assert g.find("s:rect[@data-resolution='unresolved']",NS) is not None
    else:
        assert "Sequence undecided" in text(g)
        assert g.find("s:rect[@data-entry]",NS) is None


def test_unknown_sheet_and_null_frame_never_draw_guessed_geometry():
    raw=example()
    asset(raw)["sheet"]=None
    a,r=parsed(raw)
    assert a.metadata_status=="needs_decisions"
    assert r.find(".//s:rect[@data-sheet='declared']",NS) is None
    assert not r.findall(".//s:g[@data-frame-ordinal]",NS)
    assert "No positioned atlas drawing is inferred" in text(r)
    raw=example()
    asset(raw)["frames"][0]["rect"]=None
    a,r=parsed(raw)
    assert r.find(".//s:g[@data-frame-ordinal='1']",NS) is None
    assert "Rect undecided" in text(r)
    assert r.find(".//s:g[@data-detail-frame='1']",NS) is not None


def test_partial_outside_and_entirely_outside_rectangles_bounded_clip():
    raw=example()
    a=asset(raw)
    a["sheet"]={"width":4,"height":4}
    a["frames"][0]["rect"]={"x":3,"y":0,"width":16,"height":16}
    a["frames"][1]["rect"]={"x":4096,"y":4096,"width":4096,"height":4096}
    answer,r=parsed(raw)
    assert answer.metadata_status=="inconsistent"
    partial=r.find(".//s:g[@data-frame-ordinal='1']",NS)
    outside=r.find(".//s:g[@data-frame-ordinal='2']",NS)
    assert partial.attrib["data-drawn"]=="clipped"
    assert outside.attrib["data-drawn"]=="outside_not_visible"
    assert outside.find("s:rect",NS) is None
    q=partial.find("s:rect[@data-rect='source']",NS)
    sheet=r.find(".//s:rect[@data-sheet='declared']",NS)
    assert float(q.attrib["width"])==pytest.approx(float(sheet.attrib["width"])/4)
    assert q.attrib["stroke-dasharray"]=="5 3"
    assert "4096, 4096, 4096, 4096" in text(outside)
    assert "rect outside sheet" in text(r)


def multi_page():
    raw=example()
    a=asset(raw)
    a["sheet"]["width"]=272
    base=a["frames"][0]
    for i in range(3,17):
        f=copy.deepcopy(base);f["id"]="frame_"+str(i+1);f["rect"]["x"]=16*i
        a["frames"].append(f)
    for i in range(3,6):
        clip=copy.deepcopy(a["clips"][0]);clip["id"]="clip_"+str(i);a["clips"].append(clip)
    existing={(t["from"],t["to"],t["trigger"]) for t in a["transitions"]}
    for c in a["clips"]:
        for d in a["clips"]:
            if len(a["transitions"])>=13:
                break
            edge=(c["id"],d["id"],"input")
            if edge not in existing:
                a["transitions"].append({"from":edge[0],"to":edge[1],"trigger":edge[2]})
                existing.add(edge)
    return raw


def test_pagination_explicit_no_silent_truncation():
    raw=multi_page()
    a,first=parsed(raw,page=1)
    b,second=parsed(raw,page=2)
    assert a.metadata_status==b.metadata_status=="consistent"
    assert a.page_count==b.page_count==2 and b.page==2
    assert len(first.findall(".//s:g[@data-frame-ordinal]",NS))==17
    assert len(second.findall(".//s:g[@data-frame-ordinal]",NS))==17
    assert len(first.findall(".//s:g[@data-detail-frame]",NS))==16
    assert len(second.findall(".//s:g[@data-detail-frame]",NS))==1
    assert len(first.findall(".//s:g[@data-clip-ordinal]",NS))==4
    assert len(second.findall(".//s:g[@data-clip-ordinal]",NS))==1
    assert len(first.findall(".//s:g[@data-transition]",NS))==12
    assert len(second.findall(".//s:g[@data-transition]",NS))==1
    assert "Page 2 of 2" in text(second)
    assert "17-17 of 17" in text(second)
    assert "13-13 of 13" in text(second)
    with pytest.raises(svg.SchematicError,match="available page count"):
        svg.build_schematic(raw,page=3)


def test_issue_pagination_uses_real_metadata_ordinal_locations():
    raw=example();a=asset(raw)
    a["frames"]=[{"id":"frame_"+str(i),"rect":None,"anchor":None,"collision":None} for i in range(12)]
    a["clips"]=[]
    a["transitions"]=[]
    review=ah.review_handoff(raw)
    pages=(len(review["issues"])+svg.ISSUES_PER_PAGE-1)//svg.ISSUES_PER_PAGE
    observed=[]
    for i in range(1,pages+1):
        schematic,r=parsed(raw,page=i)
        assert schematic.page_count==pages
        observed.extend(int(e.attrib["data-issue"]) for e in r.findall(".//s:g[@data-issue]",NS))
    assert observed==list(range(1,len(review["issues"])+1))


def test_dense_timeline_all_subpixel_segments_bounded():
    raw=example()
    c=asset(raw)["clips"][0]
    c["frames"]=["idle_a"]*1021
    c["timing"]={"kind":"durations_ms","values":[1]+[60000]*1020}
    answer,r=parsed(raw)
    assert answer.metadata_status=="consistent"
    g=r.find(".//s:g[@data-clip-ordinal='1']",NS)
    seg=g.findall("s:rect[@data-entry]",NS)
    assert len(seg)==1021
    assert 0 < float(seg[0].attrib["width"]) < .001
    assert len(answer.svg.encode()) < svg.MAX_SVG_BYTES
    assert "+1011 entries" in text(g)
    assert "All sequence segments are drawn" in text(g)


def test_explicit_asset_selection_no_guess_duplicates_or_case_insensitive():
    raw=example()
    other=copy.deepcopy(asset(raw));other["id"]="second"
    raw["assets"].append(other)
    with pytest.raises(svg.SchematicError) as err:
        svg.build_schematic(raw)
    assert err.value.code=="asset_required"
    a,r=parsed(raw,asset_id="second")
    assert a.asset_id=="second" and "Asset: second" in text(r)
    for bad in ("Second",MARK):
        with pytest.raises(svg.SchematicError) as err:
            svg.build_schematic(raw,asset_id=bad)
        assert err.value.code=="asset_unavailable" and MARK not in str(err.value)
    other["id"]="player"
    with pytest.raises(svg.SchematicError,match="not uniquely"):
        svg.build_schematic(raw,asset_id="player")


@pytest.mark.parametrize("bad", [0,-1,True,2.2])
def test_page_invalid_pure_fixed_error(bad):
    with pytest.raises(svg.SchematicError) as err:
        svg.build_schematic(example(),page=bad)
    assert err.value.code=="page_invalid"


def test_bad_id_or_unknown_field_never_serialized_as_xml():
    raw=example()
    asset(raw)["frames"][0]["id"]=MARK
    with pytest.raises(ah.HandoffInputError) as err:
        svg.build_schematic(raw)
    assert MARK not in str(err.value) and err.value.code=="identifier"
    raw=example();asset(raw)["private_path"]=MARK
    with pytest.raises(ah.HandoffInputError) as err:
        svg.build_schematic(raw)
    assert MARK not in str(err.value) and err.value.code=="asset_shape"


def luminance(color):
    parts=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    linear=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in parts]
    return sum(a*b for a,b in zip(linear,(.2126,.7152,.0722),strict=True))


@pytest.mark.parametrize("theme",["light","dark"])
def test_text_and_status_palette_normal_text_contrast(theme):
    c=svg._COLORS[theme]
    for a,b in (("text","panel"),("text","background"),("muted","panel"),
                ("muted","board"),("conflict","conflict_fill"),("decision","decision_fill"),("accent","accent_fill")):
        hi,lo=sorted((luminance(c[a]),luminance(c[b])),reverse=True)
        assert (hi+.05)/(lo+.05)>=4.5,(theme,a,b)


def run_cli(tmp_path, raw, *flags):
    return subprocess.run(
        [sys.executable,"-B","-m","pixelforge.animation_handoff_svg","--stdin",*flags],
        cwd=tmp_path,env={**os.environ,"PYTHONPATH":str(ROOT/"src"),"PYTHONDONTWRITEBYTECODE":"1",
                          "PIXELFORGE_MODEL":MARK,"PIXELFORGE_API_KEY":MARK,
                          "PIXELFORGE_TIMEOUT":"invalid","PYTHONIOENCODING":"ascii"},
        input=raw if isinstance(raw,bytes) else json.dumps(raw).encode(),capture_output=True,
        timeout=10,check=False,
    )


def test_actual_subprocess_cli_utf8_static_example_and_fixed_refusals(tmp_path):
    marker=tmp_path/"project.txt";marker.write_text(MARK)
    raw=example()
    got=run_cli(tmp_path,raw,"--theme","dark")
    assert got.returncode==0 and got.stderr==b""
    assert got.stdout.decode()==svg.render_schematic(raw,theme="dark")
    raw["assets"][0]["sheet"]=None
    unresolved=run_cli(tmp_path,raw)
    assert unresolved.returncode==1 and not unresolved.stderr and b"Sheet dimensions undecided" in unresolved.stdout
    bad=run_cli(tmp_path,raw,"--asset",MARK)
    assert bad.returncode==2 and not bad.stdout and MARK.encode() not in bad.stderr
    bad=run_cli(tmp_path,raw,"--page","999")
    assert bad.returncode==2 and not bad.stdout
    for flag in ("--page","--theme"):
        bad=run_cli(tmp_path,raw,flag,MARK)
        assert bad.returncode==2 and not bad.stdout and MARK.encode() not in bad.stderr
    bad=run_cli(tmp_path,b'{"schema":"bad","schema":"other"}')
    assert bad.returncode==2 and not bad.stdout and b"duplicate" in bad.stderr
    assert list(tmp_path.iterdir())==[marker] and marker.read_text()==MARK


def test_no_network_or_native_execution_in_pure_cli(monkeypatch):
    def deny(*args,**kwargs):
        pytest.fail("Metadata schematic must not contact provider or native execution")
    monkeypatch.setattr(socket,"socket",deny)
    monkeypatch.setattr(socket,"getaddrinfo",deny)
    monkeypatch.setattr(subprocess,"Popen",deny)
    monkeypatch.setattr(sys,"stdin",io.TextIOWrapper(io.BytesIO(EXAMPLE.read_bytes()),encoding="ascii"))
    out,err=io.StringIO(),io.StringIO()
    monkeypatch.setattr(sys,"stdout",out)
    monkeypatch.setattr(sys,"stderr",err)
    assert svg.main(["--stdin"])==0 and err.getvalue()==""
    assert ET.fromstring(out.getvalue()).tag.endswith("svg")


@pytest.mark.skipif(not Path("/dev/full").exists(),reason="platform has no failing output sink")
def test_output_failure_real_process_fixed_exit(tmp_path):
    env={**os.environ,"PYTHONPATH":str(ROOT/"src"),"PYTHONDONTWRITEBYTECODE":"1"}
    with Path("/dev/full").open("wb") as sink:
        p=subprocess.run([sys.executable,"-B","-m","pixelforge.animation_handoff_svg","--stdin"],
                         cwd=tmp_path,env=env,input=EXAMPLE.read_bytes(),stdout=sink,
                         stderr=subprocess.PIPE,check=False,timeout=10)
    assert p.returncode==2
    assert p.stderr==b"PixelForge animation schematic: Could not write the complete animation handoff result.\n"



def test_identical_alias_rectangles_and_duplicate_ids_not_inferred():
    raw=example();a=asset(raw)
    a["frames"][1]["rect"]=copy.deepcopy(a["frames"][0]["rect"])
    answer,r=parsed(raw)
    assert answer.metadata_status=="consistent"
    groups=r.findall(".//s:g[@data-frame-ordinal]",NS)
    assert len(groups)==3
    left,alias=[g.find("s:rect[@data-rect='source']",NS) for g in groups[:2]]
    for k in ("x","y","width","height"):
        assert left.attrib[k]==alias.attrib[k]
    # Separate exact identifiers remain separately documented.
    assert "idle_a" in text(groups[0]) and "idle_b" in text(groups[1])
    a["frames"][1]["id"]="idle_a"
    answer,r=parsed(raw)
    assert answer.metadata_status=="inconsistent"
    g=r.find(".//s:g[@data-clip-ordinal='1']",NS)
    entries=g.findall("s:rect[@data-entry]",NS)
    assert all(e.attrib["data-resolution"]=="unresolved" for e in entries)
    assert "unavailable (unresolved sequence)" in text(g)


def test_noncollision_metadata_has_no_fabricated_collision_marker():
    raw=example();a=asset(raw)
    for f in a["frames"]:
        f["collision"]={"kind":"none"}
    for c in a["clips"]:
        c["collision_policy"]="none"
    answer,r=parsed(raw)
    assert answer.metadata_status=="consistent"
    assert r.findall(".//s:rect[@data-marker='collision']",NS)==[]
    assert "Collision none" in text(r)


def test_extreme_aspect_ratio_preserves_scale_without_huge_canvas():
    raw=example();a=asset(raw)
    a["sheet"]={"width":4096,"height":1}
    answer,r=parsed(raw)
    sheet=r.find(".//s:rect[@data-sheet='declared']",NS)
    assert float(sheet.attrib["width"])/float(sheet.attrib["height"])==pytest.approx(4096,rel=.001)
    assert int(r.attrib["height"])<=svg.MAX_HEIGHT
    assert answer.metadata_status=="inconsistent"


def test_selected_asset_summary_distinguishes_whole_plan_status():
    raw=example();second=copy.deepcopy(asset(raw));second["id"]="another";second["sheet"]=None
    raw["assets"].append(second)
    a,r=parsed(raw,asset_id="player")
    assert a.metadata_status=="needs_decisions"
    assert "Whole plan status; selected asset issues: 0." in text(r)
    assert "No open issues recorded for this asset." in text(r)


def test_cli_conflicting_geometry_returns_actual_schematic_and_nonzero(tmp_path):
    raw=example();asset(raw)["frames"][0]["rect"]["x"]=4096
    a=run_cli(tmp_path,raw)
    assert a.returncode==1 and not a.stderr
    r=ET.fromstring(a.stdout)
    assert "INCONSISTENT" in text(r) and "rect outside sheet" in text(r)
