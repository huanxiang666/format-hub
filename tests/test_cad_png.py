"""CAD PNG export uses the existing vector renderer with bounded DPI."""
import ezdxf
from PIL import Image
import pytest

from app import engines
from app.engines import catalog, execute


def test_converter_native_crash_has_actionable_dwg_error(monkeypatch):
    if engines.os.name != 'posix':
        pytest.skip('signal return codes are POSIX-specific')
    import signal
    monkeypatch.setattr(engines.subprocess,'run',lambda *a,**k: engines.subprocess.CompletedProcess(a[0],-signal.SIGSEGV,'','native crash'))
    with pytest.raises(ValueError,match='引擎发生原生崩溃.*使用 DXF 输入'):
        engines._run(['/opt/format-hub/dwg2dxf','-o','out.dxf','input.dwg'])


def test_catalog_advertises_cad_png_and_dpi():
    cad=next(tool for tool in catalog() if tool['id']=='cad_convert')
    assert 'png' in cad['targets']
    dpi=next(option for option in cad['options'] if option['name']=='dpi')
    assert (dpi['default'],dpi['min'],dpi['max'])==(150,72,600)


def test_cad_png_renders_real_dxf_and_requested_dpi(tmp_path):
    source=tmp_path/'fixture.dxf';doc=ezdxf.new('R2010');msp=doc.modelspace()
    msp.add_line((0,0),(100,60));msp.add_circle((50,30),12);doc.saveas(source)
    output=execute('cad_convert',[source],tmp_path/'out',{'target':'png','dpi':150,'cad_quality':'balanced'})[0]
    with Image.open(output) as image:
        assert image.format=='PNG'
        assert image.width>100 and image.height>60
        image.load()
        colors=image.convert('RGB').getcolors(maxcolors=1_000_000)
        assert colors and len(colors)>8


def test_cad_a0_png_default_dpi_stays_within_pixel_budget(tmp_path):
    import re
    source=tmp_path/'a0.dxf';doc=ezdxf.new();doc.modelspace().add_line((0,0),(1189,841));doc.saveas(source)
    tool=next(item for item in catalog() if item['id']=='cad_convert')
    dpi=next(option['default'] for option in tool['options'] if option['name']=='dpi')
    assert dpi==150
    vector=execute('cad_convert',[source],tmp_path/'vector',{'target':'svg'})[0].read_text(encoding='utf-8')
    match=re.search(r"<svg[^>]*\bwidth=['\"]([0-9.]+)mm['\"][^>]*\bheight=['\"]([0-9.]+)mm['\"]",vector)
    assert match,vector[:500]
    width=round(float(match.group(1))*dpi/25.4);height=round(float(match.group(2))*dpi/25.4)
    assert width*height<60_000_000
    output=execute('cad_convert',[source],tmp_path/'out',{'target':'png'})[0]
    with Image.open(output) as image:assert image.width==width and image.height==height


def test_cad_png_rejects_output_above_pixel_budget(tmp_path):
    source=tmp_path/'fixture.dxf';doc=ezdxf.new();doc.modelspace().add_line((0,0),(10000,10000));doc.saveas(source)
    with pytest.raises(ValueError,match='6000 万像素预算'):
        execute('cad_convert',[source],tmp_path/'out',{'target':'png','dpi':600})
    assert not list((tmp_path/'out').glob('*.png'))
