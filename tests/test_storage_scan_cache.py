"""Bounded quota scan cache must remain correct around app-owned writes."""
import time
from pathlib import Path

from app import server


def test_storage_scan_cache_reuses_recent_tree_but_expires_and_forces(tmp_path,monkeypatch):
    root=tmp_path/'data';jobs=root/'jobs';jobs.mkdir(parents=True)
    (jobs/'job').mkdir();(jobs/'job'/'one.bin').write_bytes(b'a'*10)
    monkeypatch.setattr(server,'DATA',root)
    monkeypatch.setattr(server,'STORAGE_SCAN_TTL',2.0)
    original=server._scan_storage_used;calls=[]
    def scan():calls.append(time.monotonic());return original()
    monkeypatch.setattr(server,'_scan_storage_used',scan)
    server.invalidate_storage_cache()
    assert server.storage_used()==10
    assert server.storage_used()==10
    assert len(calls)==1
    (jobs/'job'/'two.bin').write_bytes(b'b'*7)
    assert server.storage_used()==10
    assert server.storage_used(force=True)==17
    assert len(calls)==2
    server._storage_cache['checked_at']-=3
    assert server.storage_used()==17
    assert len(calls)==3


def test_upload_requests_take_one_forced_snapshot_and_reconcile_inflight(tmp_path,monkeypatch):
    import asyncio
    from starlette.requests import Request
    root=tmp_path/'data';jobs=root/'jobs';jobs.mkdir(parents=True)
    (jobs/'existing').mkdir();(jobs/'existing'/'old.bin').write_bytes(b'x'*10)
    monkeypatch.setattr(server,'DATA',root);monkeypatch.setattr(server,'STORAGE_SCAN_TTL',60.0)
    calls=[];original=server._scan_storage_used
    def scan():calls.append(1);return original()
    monkeypatch.setattr(server,'_scan_storage_used',scan)
    body=b'--X\r\nContent-Disposition: form-data; name="operation"\r\n\r\nnoop\r\n--X--\r\n'
    async def receive():return {'type':'http.request','body':body,'more_body':False}
    request=Request({'type':'http','method':'POST','path':'/api/jobs','headers':[(b'content-type',b'multipart/form-data; boundary=X')],'query_string':b''},receive)
    async def consume():
        async with server.parse_upload(request) as form:
            assert form['operation']=='noop'
    asyncio.run(consume())
    assert len(calls)==1
    assert server.storage_used()==10


def test_concurrent_upload_reservations_share_one_global_quota(tmp_path,monkeypatch):
    import threading
    from concurrent.futures import ThreadPoolExecutor
    root=tmp_path/'data';jobs=root/'jobs';jobs.mkdir(parents=True)
    (jobs/'existing').mkdir();(jobs/'existing'/'old.bin').write_bytes(b'x'*40)
    monkeypatch.setattr(server,'DATA',root);monkeypatch.setattr(server,'STORAGE_MB',1)
    server.upload_inflight=0;server.invalidate_storage_cache()
    snapshot=server.storage_used(force=True)
    barrier=threading.Barrier(2)
    from types import SimpleNamespace
    requests=[SimpleNamespace(state=SimpleNamespace(upload_reserved=0)) for _ in range(2)]
    def reserve(request):
        barrier.wait(timeout=3)
        return server.reserve_upload_chunk(request,snapshot,1024**2,600_000)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(reserve,requests))
        assert sorted(results)==[False,True],results
        assert server.upload_inflight==600_000
        assert server.storage_used_with_uploads(force=True)==600_040
    finally:
        server.upload_inflight=0
    assert server.upload_inflight==0
    assert server.storage_used_with_uploads(force=True)==40


def test_worker_poll_uses_bounded_snapshot_but_terminal_check_is_fresh(tmp_path,monkeypatch):
    root=tmp_path/'data';jobs=root/'jobs';jobs.mkdir(parents=True)
    monkeypatch.setattr(server,'DATA',root);monkeypatch.setattr(server,'STORAGE_SCAN_TTL',2.0)
    calls=[];original=server._scan_storage_used
    def scan():calls.append(time.monotonic());return original()
    monkeypatch.setattr(server,'_scan_storage_used',scan)
    server.invalidate_storage_cache()
    assert server.storage_used(force=True)==0
    for _ in range(10): assert server.storage_used()==0
    assert len(calls)==1
    directory=jobs/'active';directory.mkdir();(directory/'large.bin').write_bytes(b'x'*101)
    assert server.storage_used()==0
    assert server.storage_used(force=True)==101
    assert len(calls)==2


def test_worker_poll_uses_ttl_snapshot_while_terminal_check_forces_refresh(tmp_path,monkeypatch):
    root=tmp_path/'data';jobs=root/'jobs';jobs.mkdir(parents=True)
    monkeypatch.setattr(server,'DATA',root);monkeypatch.setattr(server,'STORAGE_SCAN_TTL',2.0)
    calls=[];original=server._scan_storage_used
    def scan():calls.append(time.monotonic());return original()
    monkeypatch.setattr(server,'_scan_storage_used',scan)
    assert server.storage_used(force=True)==0
    for _ in range(10):assert server.storage_used()==0
    assert len(calls)==1
    job=jobs/'active';job.mkdir();(job/'result.bin').write_bytes(b'x'*99)
    assert server.storage_used()==0
    assert server.storage_used(force=True)==99
    assert len(calls)==2


def test_worker_final_quota_check_forces_refresh_after_output(tmp_path,monkeypatch):
    root=tmp_path/'data';jobs=root/'jobs';jobs.mkdir(parents=True)
    job_id='0123456789abcdef0123456789abcdef';directory=jobs/job_id
    (directory/'output').mkdir(parents=True)
    monkeypatch.setattr(server,'DATA',root);monkeypatch.setattr(server,'STORAGE_SCAN_TTL',60.0)
    assert server.storage_used(force=True)==0
    (directory/'output'/'huge.pdf').write_bytes(b'x'*97)
    assert server.storage_used()==0
    assert server.storage_used(force=True)==97


def test_removing_app_owned_job_invalidates_storage_cache(tmp_path,monkeypatch):
    root=tmp_path/'data';jobs=root/'jobs';jobs.mkdir(parents=True)
    job_id='0123456789abcdef0123456789abcdef';directory=jobs/job_id
    directory.mkdir();(directory/'payload.bin').write_bytes(b'x'*43)
    monkeypatch.setattr(server,'DATA',root)
    server.invalidate_storage_cache()
    assert server.storage_used()==43
    server.remove_job_files(job_id)
    assert server.storage_used()==0
