"""Native DWG converter crashes/timeouts fail the child job cleanly."""
import os
import subprocess
import signal

import pytest
from app import engines


_CRASH_CODES=[(-getattr(signal,name),'原生崩溃') for name in ('SIGSEGV','SIGABRT','SIGBUS') if os.name=='posix' and hasattr(signal,name)]
_CRASH_CODES.append((9,'退出码 9'))


@pytest.mark.parametrize('returncode,phrase',_CRASH_CODES)
@pytest.mark.skipif(os.name!='posix',reason='native signal return codes are POSIX-specific')
def test_dwg_converter_nonzero_is_actionable_without_publishing_output(monkeypatch,tmp_path,returncode,phrase):
    target=tmp_path/'partial.dxf';target.write_bytes(b'incomplete')
    def run(*args,**kwargs):
        assert kwargs.get('timeout')==1200
        return subprocess.CompletedProcess(args[0],returncode,'','native converter failed')
    monkeypatch.setattr('app.processes.run_external',run)
    with pytest.raises(ValueError,match=phrase):
        engines._run(['/tmp/dwg2dxf','-o',str(target),'input.dwg'],timeout=1200)
    assert target.read_bytes()==b'incomplete'


def test_dwg_converter_timeout_is_bounded_and_actionable(monkeypatch):
    def run(*args,**kwargs):
        assert kwargs['timeout']==1200
        raise subprocess.TimeoutExpired(args[0],1200)
    monkeypatch.setattr('app.processes.run_external',run)
    with pytest.raises(ValueError,match='超过 CAD 单任务时限 1200 秒，已终止外部转换进程'):
        engines._run(['/tmp/dwg2dxf','input.dwg'],timeout=1200)
