"""Explicit local pixel asset integrity with synthetic PNG fixtures only."""
from __future__ import annotations

import hashlib
import json
import os
import random
import struct
import urllib.request
import zlib

import pytest

from pixelforge import asset_integrity as asset

PRIVATE = "synthetic-private-asset-marker-679da"


def chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data)) + kind + data
        + struct.pack(">I", zlib.crc32(data, zlib.crc32(kind)) & 0xFFFFFFFF)
    )


def header(width=4, height=4, depth=8, color=6, interlace=0):
    return chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, depth, color, 0, 0, interlace))


def rows(width=4, height=4, channels=4, filter_byte=0):
    return b"".join(
        bytes([filter_byte]) + bytes((x + y + i) % 256 for x in range(width) for i in range(channels))
        for y in range(height)
    )


def png(width=4, height=4, *, color=6, depth=8, interlace=0, payload=None,
        extra=(), split=False, compressed=None):
    channels = 3 if color == 2 else 4
    packed = compressed if compressed is not None else zlib.compress(
        payload if payload is not None else rows(width, height, channels)
    )
    idat = ([chunk(b"IDAT", packed[:len(packed)//2]), chunk(b"IDAT", packed[len(packed)//2:])]
            if split else [chunk(b"IDAT", packed)])
    return (asset._SIGNATURE + header(width, height, depth, color, interlace)
            + b"".join(extra) + b"".join(idat) + chunk(b"IEND", b""))


def entry(filename, data, *, asset_id="Hero", width=4, height=4, sheet=False):
    value = {"id": asset_id, "path": "assets/" + filename,
             "sha256": hashlib.sha256(data).hexdigest(),
             "kind": "sprite_sheet" if sheet else "image",
             "width": width, "height": height}
    if sheet:
        value.update(frame_width=2, frame_height=2)
    return value


@pytest.fixture
def project(tmp_path, monkeypatch):
    if not asset._supports_reader():
        pytest.skip("native descriptor paths unavailable for actual local fixture")
    monkeypatch.setattr(urllib.request, "urlopen",
                        lambda *a, **k: pytest.fail("network forbidden"))
    for target in ("socket.socket", "socket.getaddrinfo", "subprocess.Popen"):
        monkeypatch.setattr(target, lambda *a, **k: pytest.fail("external I/O forbidden"))
    root = tmp_path / "project"
    root.mkdir()
    (root / "assets").mkdir()
    return root


def manifest(root, entries):
    path = root / asset.MANIFEST_NAME
    path.write_text(json.dumps({"schema": asset.MANIFEST_SCHEMA, "assets": entries}),
                    encoding="utf-8")
    return path


def selected(root, data, **kwargs):
    filename = kwargs.pop("filename", PRIVATE + ".png")
    path = root / "assets" / filename
    path.write_bytes(data)
    manifest(root, [entry(filename, data, **kwargs)])
    return path


def assert_failure(root, code, status="invalid", *, checked=0, pos=1):
    result = asset.verify_local_assets(root)
    asset.validate_asset_result(result)
    assert not result["ok"]
    assert (result["issue_code"], result["status"], result["verified_count"],
            result["failed_position"]) == (code, status, checked, pos)
    assert PRIVATE not in json.dumps(result)
    return result


@pytest.mark.parametrize("color", [2, 6])
def test_actual_complete_png_and_sheet_profile_read_only(project, color):
    first = png(color=color, split=True, extra=(chunk(b"sRGB", b"\0"),))
    second = png(payload=rows(filter_byte=4))
    (project / "assets/first.png").write_bytes(first)
    (project / "assets/second.png").write_bytes(second)
    source = manifest(project, [entry("first.png", first), entry("second.png", second,
                                                                asset_id="Other", sheet=True)])
    before = {p: (p.read_bytes(), p.stat().st_ino)
              for p in (source, project/"assets/first.png", project/"assets/second.png")}
    result = asset.verify_local_assets(project)
    assert result == {
        "schema": asset.RESULT_SCHEMA, "profile": asset.PROFILE, "ok": True,
        "status": "verified_profile", "selected_count": 2, "verified_count": 2,
        "failed_position": None, "issue_code": "none", "caveats": list(asset.CAVEATS),
    }
    for path, value in before.items():
        assert (path.read_bytes(), path.stat().st_ino) == value


@pytest.mark.parametrize(
    "data,code,status",
    [
        (b"not a png", "png_signature_invalid", "invalid"),
        (png()[:-1] + bytes([png()[-1] ^ 1]), "png_crc_mismatch", "invalid"),
        (png()[:-12], "png_chunk_invalid", "invalid"),
        (png() + b"x", "png_chunk_invalid", "invalid"),
        (png(2, 2), "png_dimension_mismatch", "invalid"),
        (png(depth=4, color=3, extra=(chunk(b"PLTE", b"\x00\x00\x00"),)),
         "png_unsupported_encoding", "unverified"),
        (png(interlace=1), "png_unsupported_encoding", "unverified"),
        (png(color=7), "png_chunk_invalid", "invalid"),
        (png(extra=(chunk(b"tEXt", PRIVATE.encode()),)), "png_unsupported_feature", "unverified"),
        (png(extra=(chunk(b"acTL", struct.pack(">II", 1, 0)),)),
         "png_unsupported_feature", "unverified"),
        (png(payload=rows(filter_byte=5)), "png_decode_invalid", "invalid"),
        (png(payload=rows()[:-1]), "png_decode_invalid", "invalid"),
        (png(payload=rows()+b"x"), "png_decode_invalid", "invalid"),
        (png(compressed=b"invalid zlib"), "png_decode_invalid", "invalid"),
        (png(compressed=zlib.compress(rows()) + zlib.compress(b"x")),
         "png_decode_invalid", "invalid"),
        (asset._SIGNATURE+header()+header()+chunk(b"IDAT",zlib.compress(rows()))+chunk(b"IEND",b""),
         "png_chunk_invalid", "invalid"),
        (asset._SIGNATURE+header()+chunk(b"IEND",b""), "png_chunk_invalid", "invalid"),
        (png(extra=(chunk(b"sRGB", b"\x09"),)), "png_chunk_invalid", "invalid"),
    ],
)
def test_actual_png_bytes_malformed_or_unsupported_no_false_pass(project, data, code, status):
    path = selected(project, data)
    assert_failure(project, code, status)
    assert path.read_bytes() == data


def test_digest_mismatch_before_decode(project):
    path = selected(project, png())
    path.write_bytes(png(color=2))
    assert_failure(project, "asset_digest_mismatch")


def test_tiny_declared_image_cannot_decompress_a_bomb(project, monkeypatch):
    data = png(1, 1, payload=b"\0" * (1024 * 1024))
    selected(project, data, width=1, height=1)
    real=zlib.decompressobj
    output=[]
    class Decoder:
        def __init__(self):
            self.inner=real()
        def __getattr__(self,key):
            return getattr(self.inner,key)
        def decompress(self,payload,max_length):
            block=self.inner.decompress(payload,max_length)
            output.append((max_length,len(block)))
            return block
    monkeypatch.setattr(asset.zlib,"decompressobj",Decoder)
    assert_failure(project,"png_decode_invalid")
    assert output and sum(n for _,n in output)<=6  # 5 scanline bytes + one sentinel
    assert max(limit for limit,_ in output)<=6


def test_large_valid_sheet_streams_exact_scanline_budget(project, monkeypatch):
    width=height=asset.MAX_DIMENSION
    row=b"\0"+b"\x11\x22\x33\xff"*width
    compressor=zlib.compressobj()
    pieces=[compressor.compress(row) for _ in range(height)]
    pieces.append(compressor.flush())
    payload=b"".join(pieces)
    data=png(width,height,compressed=payload)
    selected(project,data,width=width,height=height)
    real=zlib.decompressobj
    observed=[]
    class Decoder:
        def __init__(self):self.inner=real()
        def __getattr__(self,key):return getattr(self.inner,key)
        def decompress(self,payload,max_length):
            block=self.inner.decompress(payload,max_length)
            observed.append((max_length,len(block)))
            return block
    monkeypatch.setattr(asset.zlib,"decompressobj",Decoder)
    assert asset.verify_local_assets(project)["ok"]
    assert sum(n for _,n in observed)==(width*4+1)*height
    assert max(limit for limit,_ in observed)<=asset.OUTPUT_CHUNK
    assert max(n for _,n in observed)<=asset.OUTPUT_CHUNK


def test_manifest_duplicate_member_id_and_paths_rejected_before_asset_reads(project, monkeypatch):
    path=project/asset.MANIFEST_NAME
    data=png()
    actual=entry("a.png",data)
    real=asset._read_selected
    reads=[]
    def counted(workspace,relative,**kwargs):
        reads.append(relative)
        return real(workspace,relative,**kwargs)
    monkeypatch.setattr(asset,"_read_selected",counted)
    path.write_bytes(b'{"schema":"pixelforge.local-assets.v1","assets":[],"\\u0061ssets":[]}')
    assert_failure(project,"manifest_duplicate_name",pos=None)
    manifest(project,[actual,dict(actual,id="hero",path="assets/b.png")])
    assert_failure(project,"duplicate_asset_id",pos=2)
    manifest(project,[actual,dict(actual,id="Another",path="assets/A.png")])
    assert_failure(project,"duplicate_asset_path",pos=2)
    assert reads==[asset.MANIFEST_NAME]*3


@pytest.mark.parametrize("filename",["../outside.png","/absolute.png","assets/../x.png",
                                      "assets/\\other.png","assets/.hidden.png","assets/x.svg",
                                      "https://example.invalid/x.png","assets/x.png/"])
def test_manifest_never_accepts_arbitrary_path(project,filename):
    data=png()
    value=entry("a.png",data);value["path"]=filename
    manifest(project,[value])
    assert_failure(project,"asset_path_invalid")


@pytest.mark.parametrize("changes,code,status",[
    ({"width":True},"asset_schema_invalid","invalid"),
    ({"height":99999},"asset_dimension_limit","resource_limited"),
    ({"kind":"sprite_sheet","frame_width":3,"frame_height":2},"frame_geometry_invalid","invalid"),
    ({"width":2048,"height":2048,"kind":"sprite_sheet","frame_width":1,"frame_height":1},
     "frame_geometry_invalid","invalid"),
    ({"sha256":"wrong"},"asset_schema_invalid","invalid"),
    ({"id":"bad/path"},"asset_schema_invalid","invalid"),
    ({"extra":PRIVATE},"asset_schema_invalid","invalid"),
])
def test_declared_asset_metadata_bounded_before_read(project,changes,code,status):
    value=entry("a.png",png());value.update(changes)
    manifest(project,[value])
    assert_failure(project,code,status)


def test_explicit_count_size_and_complexity_limits(project):
    data=png()
    manifest(project,[entry(f"{i}.png",data,asset_id=f"Asset{i}") for i in range(asset.MAX_ASSETS+1)])
    assert_failure(project,"manifest_count_invalid",pos=None)
    (project/asset.MANIFEST_NAME).write_bytes(b" "*(asset.MAX_MANIFEST_BYTES+1))
    assert_failure(project,"manifest_size_limit","resource_limited",pos=None)
    (project/asset.MANIFEST_NAME).write_bytes(b"["*1500+b"0"+b"]"*1500)
    assert_failure(project,"manifest_complexity_limit","resource_limited",pos=None)


def test_file_and_aggregate_raw_decoded_budgets(project,monkeypatch):
    data=png()
    path=selected(project,data)
    with path.open("wb") as file:
        file.truncate(asset.MAX_FILE_BYTES+1)
    assert_failure(project,"asset_size_limit","resource_limited")
    path.unlink()
    (project/"assets/a.png").write_bytes(data)
    (project/"assets/b.png").write_bytes(data)
    manifest(project,[entry("a.png",data),entry("b.png",data,asset_id="Other")])
    with monkeypatch.context() as scoped:
        scoped.setattr(asset,"MAX_TOTAL_RAW_BYTES",2*len(data)-1)
        assert_failure(project,"asset_total_raw_limit","resource_limited",checked=1,pos=2)
    with monkeypatch.context() as scoped:
        scoped.setattr(asset,"MAX_TOTAL_DECODED_BYTES",2*((4*4+1)*4)-1)
        assert_failure(project,"asset_total_decoded_limit","resource_limited",checked=1,pos=2)
    with monkeypatch.context() as scoped:
        scoped.setattr(asset,"MAX_DECODED_BYTES",(4*4+1)*4-1)
        assert_failure(project,"asset_decoded_limit","resource_limited",checked=0,pos=1)


def test_chunk_count_limit_checked_before_decoding_unbounded_stream(project,monkeypatch):
    packed=zlib.compress(rows())
    data=(asset._SIGNATURE+header()+chunk(b"IDAT",b"")*10
          +chunk(b"IDAT",packed)+chunk(b"IEND",b""))
    selected(project,data)
    monkeypatch.setattr(asset,"MAX_PNG_CHUNKS",8)
    assert_failure(project,"png_chunk_limit","resource_limited")


def test_symlink_hardlink_and_special_assets_never_read_payload(project,monkeypatch):
    data=png()
    source=project.parent/"synthetic-outside.png"
    source.write_bytes(data)
    target=project/"assets"/"selected.png"
    manifest(project,[entry("selected.png",data)])
    source_info=source.stat()
    real=os.read
    def read(fd,size):
        if os.path.samestat(source_info,os.fstat(fd)):
            pytest.fail("read external synthetic file")
        return real(fd,size)
    monkeypatch.setattr(os,"read",read)
    try:
        target.symlink_to(source)
    except OSError:
        pytest.skip("symlink fixture unavailable")
    assert_failure(project,"asset_path_invalid")
    target.unlink()
    try:
        os.link(source,target)
    except OSError:
        pytest.skip("hardlink fixture unavailable")
    assert_failure(project,"asset_not_regular")
    target.unlink()
    if hasattr(os,"mkfifo"):
        os.mkfifo(target)
        assert_failure(project,"asset_not_regular")
    assert source.read_bytes()==data


def test_growth_after_selected_asset_stat_reads_only_admitted_size_plus_one(project,monkeypatch):
    data=png()
    target=selected(project,data)
    before=target.stat()
    real=os.read
    count=0
    grown=False
    def read(fd,size):
        nonlocal count,grown
        if os.path.samestat(before,os.fstat(fd)):
            if not grown:
                grown=True
                with target.open("ab") as file:file.write(b"X"*10000)
            block=real(fd,size)
            count+=len(block)
            return block
        return real(fd,size)
    monkeypatch.setattr(os,"read",read)
    assert_failure(project,"asset_changed","unverified")
    assert grown and count<=len(data)+1


def test_missing_later_asset_is_not_successful_partial_bundle(project):
    data=png()
    (project/"assets/first.png").write_bytes(data)
    manifest(project,[entry("first.png",data),entry("missing.png",data,asset_id="Other")])
    result=assert_failure(project,"asset_missing",checked=1,pos=2)
    assert result["selected_count"]==2


def test_missing_native_descriptor_support_never_opens_workspace(project,monkeypatch):
    monkeypatch.setattr(asset,"_supports_reader",lambda:False)
    monkeypatch.setattr(asset,"Workspace",lambda *a,**k:pytest.fail("opened workspace"))
    assert_failure(project,"descriptor_paths_unavailable","unverified",pos=None)


def test_unknown_output_fields_or_inconsistent_partial_result_rejected(project):
    selected(project,png())
    good=asset.verify_local_assets(project)
    for changed in ({"raw_path":PRIVATE},{"verified_count":0},{"failed_position":1},
                    {"status":"invalid"},{"issue_code":"asset_missing"},{"caveats":[PRIVATE]}):
        with pytest.raises(ValueError):
            asset.validate_asset_result(dict(good,**changed))


def _descriptor_count():
    path = "/proc/self/fd"
    return len(os.listdir(path)) if os.path.isdir(path) else None


@pytest.mark.parametrize("fault", [OSError, MemoryError, KeyboardInterrupt])
def test_native_read_fault_and_interrupt_close_owned_descriptors(project, monkeypatch, fault):
    target = selected(project, png())
    before = target.stat()
    fd_count = _descriptor_count()
    real_read = os.read
    opened = []
    def read(fd, size):
        if os.path.samestat(before, os.fstat(fd)):
            opened.append(fd)
            raise fault(PRIVATE)
        return real_read(fd, size)
    monkeypatch.setattr(os, "read", read)
    if fault is KeyboardInterrupt:
        with pytest.raises(KeyboardInterrupt):
            asset.verify_local_assets(project)
    else:
        code = "asset_read_failed" if fault is OSError else "resource_limit"
        status = "unverified" if fault is OSError else "resource_limited"
        assert_failure(project, code, status)
    assert opened
    if fd_count is not None:
        assert _descriptor_count() == fd_count
    for fd in opened:
        with pytest.raises(OSError):
            os.fstat(fd)


def test_close_after_native_close_failure_is_not_successful(project, monkeypatch):
    target = selected(project, png())
    metadata = target.stat()
    count = _descriptor_count()
    original = os.close
    injected = []
    def close(fd):
        current = os.fstat(fd)
        original(fd)
        if os.path.samestat(metadata, current):
            injected.append(fd)
            raise OSError(PRIVATE)
    monkeypatch.setattr(os, "close", close)
    assert_failure(project, "asset_read_failed", "unverified")
    assert len(injected) == 1
    if count is not None:
        assert _descriptor_count() == count


def test_same_bytes_different_inode_after_stat_never_read(project, monkeypatch):
    payload = png()
    path = selected(project, payload)
    replacement = path.with_suffix(".replacement")
    replacement.write_bytes(payload)
    replacement_metadata = replacement.stat()
    original_open, original_read = os.open, os.read
    changed = []
    def open_file(name, flags, *args, **kwargs):
        if name == path.name and kwargs.get("dir_fd") is not None:
            replacement.replace(path)
            changed.append(True)
        return original_open(name, flags, *args, **kwargs)
    def read(fd, size):
        if os.path.samestat(replacement_metadata, os.fstat(fd)):
            pytest.fail("opened different file identity for payload")
        return original_read(fd, size)
    monkeypatch.setattr(asset, "_supports_reader", lambda: True)
    monkeypatch.setattr(os, "open", open_file)
    monkeypatch.setattr(os, "read", read)
    assert_failure(project, "asset_changed", "unverified")
    assert changed


def test_real_aggregate_decoded_budget_stops_fourth_maximal_sheet(project, monkeypatch):
    width = height = asset.MAX_DIMENSION
    row = b"\0" + b"\x11\x22\x33\xff" * width
    compressor = zlib.compressobj()
    payload = b"".join([compressor.compress(row) for _ in range(height)]
                       + [compressor.flush()])
    data = png(width, height, compressed=payload)
    records = []
    for i in range(4):
        filename = f"sheet{i}.png"
        (project / "assets" / filename).write_bytes(data)
        records.append(entry(filename, data, asset_id=f"Sprite{i}",
                             width=width, height=height, sheet=True))
        # Maximum-size real sheet, but no artificial per-pixel frame grid.
        records[-1].update(frame_width=32, frame_height=32)
    manifest(project, records)
    original = asset._ScanlineDecoder
    allocations = []
    class Decoder(original):
        def __init__(self, stride, height):
            allocations.append(stride * height)
            super().__init__(stride, height)
    monkeypatch.setattr(asset, "_ScanlineDecoder", Decoder)
    count = _descriptor_count()
    assert_failure(project, "asset_total_decoded_limit", "resource_limited", checked=3, pos=4)
    assert allocations == [asset.MAX_DECODED_BYTES] * 3
    if count is not None:
        assert _descriptor_count() == count


@pytest.mark.parametrize("value", [None, 12, "", "  "])
def test_invalid_workspace_argument_is_not_implicit_cwd(value):
    if not asset._supports_reader():
        pytest.skip("native descriptor paths unavailable")
    result = asset.verify_local_assets(value)
    assert result["issue_code"] == "workspace_unavailable"
    assert not result["ok"]


def test_actual_dense_raw_total_limit_before_fifth_payload_read(project, monkeypatch):
    width = height = 1000
    source = random.Random(2031)
    compressor = zlib.compressobj(level=1)
    pieces = [compressor.compress(b"\0" + source.randbytes(width * 4))
              for _ in range(height)]
    data = png(width, height, compressed=b"".join(pieces + [compressor.flush()]))
    assert len(data) < asset.MAX_FILE_BYTES
    assert 4 * len(data) < asset.MAX_TOTAL_RAW_BYTES < 5 * len(data)
    records = []
    for i in range(5):
        filename = f"dense{i}.png"
        (project / "assets" / filename).write_bytes(data)
        records.append(entry(filename, data, asset_id=f"Dense{i}", width=width, height=height))
    manifest(project, records)
    last = (project / "assets/dense4.png").stat()
    real_read = os.read
    def read(fd, size):
        if os.path.samestat(last, os.fstat(fd)):
            pytest.fail("read payload after aggregate raw limit")
        return real_read(fd, size)
    monkeypatch.setattr(os, "read", read)
    count = _descriptor_count()
    assert_failure(project, "asset_total_raw_limit", "resource_limited", checked=4, pos=5)
    if count is not None:
        assert _descriptor_count() == count


@pytest.mark.parametrize("raw", [
    b"\xff",
    b'{"schema":"pixelforge.local-assets.v1","assets":[{"id":"\\ud800"}]}',
    b'{"schema":"pixelforge.local-assets.v1","assets":[{"id":1.0}]}',
    b'{"schema":"pixelforge.local-assets.v1","assets":[{"id":NaN}]}',
    b'{"schema":"pixelforge.local-assets.v1","assets":[{"id":1e99999}]}',
    b"[]",
])
def test_malformed_utf8_surrogate_numeric_or_non_object_manifest(project, raw):
    (project / asset.MANIFEST_NAME).write_bytes(raw)
    assert_failure(project, "manifest_invalid", pos=None)


def test_manifest_accepts_optional_utf8_bom_without_normalizing_asset_bytes(project):
    selected(project, png())
    path = project / asset.MANIFEST_NAME
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    assert asset.verify_local_assets(project)["ok"]
