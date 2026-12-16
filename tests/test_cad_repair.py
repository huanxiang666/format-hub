import ezdxf
import pytest
from pathlib import Path

from app import engines


def _broken_dxf(tmp_path: Path) -> Path:
    """Simulates a LibreDWG-style DXF: INSERT referencing a missing anonymous
    block plus absent $EXTMIN/$EXTMAX page extents."""
    doc = ezdxf.new('R2007')
    msp = doc.modelspace()
    msp.add_line((0, 0), (100, 60))
    msp.add_circle((50, 30), 12)
    insert = msp.add_blockref('A$C3116e706', (10, 10))
    insert.dxf.name = 'A$C3116e706'
    del doc.header['$EXTMIN']
    del doc.header['$EXTMAX']
    p = tmp_path / 'broken.dxf'
    doc.saveas(p)
    return p


def test_cad_render_repairs_missing_block_references_and_extents(tmp_path):
    source = _broken_dxf(tmp_path)
    output = engines.execute('cad_convert', [source], tmp_path / 'out', {'target': 'pdf'})[0]
    assert output.is_file() and output.stat().st_size > 0


def test_cad_png_repair_synthesizes_page_extents(tmp_path):
    source = _broken_dxf(tmp_path)
    output = engines.execute('cad_convert', [source], tmp_path / 'out', {'target': 'png', 'dpi': 96})[0]
    from PIL import Image
    with Image.open(output) as im:
        assert im.format == 'PNG' and im.width > 10 and im.height > 10
