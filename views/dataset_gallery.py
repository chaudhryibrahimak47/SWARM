"""Browse extracted warehouse layouts without running a planner."""

from dataclasses import dataclass
from html import escape
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps
import streamlit as st

from core.warehouse import read_map
from dataset.catalog import DATASET_ROOT, SCENARIO_FAMILIES, WAREHOUSE_NAMES, map_path, scenario_numbers


@dataclass(frozen=True, slots=True)
class MapCard:
    path: Path
    custom: bool
    width: int
    height: int
    floor: int
    blocked: int
    scenarios: int
    preview: bytes


@st.cache_data(max_entries=20, show_spinner=False)
def _map_card(path: Path, modified_ns: int, custom: bool, scenarios: int) -> MapCard:
    warehouse = read_map(path)
    mask = Image.fromarray(warehouse.grid).convert('L')
    mask = ImageOps.contain(mask, (246, 104), Image.Resampling.NEAREST)
    thumbnail = ImageOps.colorize(mask, '#78a9df', '#eff6ff')
    canvas = Image.new('RGB', (260, 120), '#eff6ff')
    canvas.paste(thumbnail, ((canvas.width - thumbnail.width) // 2, (canvas.height - thumbnail.height) // 2))
    preview = BytesIO()
    canvas.save(preview, format='PNG')
    floor = int(warehouse.grid.sum())
    return MapCard(path, custom, warehouse.width, warehouse.height, floor, warehouse.grid.size - floor,
                   scenarios, preview.getvalue())


def warehouse_catalog() -> dict[str, MapCard]:
    cards = {}
    candidates = [(map_path(name), False) for name in WAREHOUSE_NAMES]
    candidates.extend((path, True) for path in sorted((DATASET_ROOT / 'custom').glob('*.map'))
                      if path.with_suffix('.scen').is_file())
    for path, custom in candidates:
        try:
            modified_ns = path.stat().st_mtime_ns
            count = 1 if custom else sum(len(scenario_numbers(path.stem, family)) for family in SCENARIO_FAMILIES)
            cards[path.stem] = _map_card(path, modified_ns, custom, count)
        except (OSError, ValueError):
            continue
    return cards


def _select_map(name: str, card: MapCard) -> None:
    st.session_state.data_source = 'Custom' if card.custom else 'Moving AI'
    if card.custom:
        st.session_state.custom_layout = card.path
    else:
        st.session_state.benchmark_layout = name


def show_gallery(current: str) -> None:
    cards = warehouse_catalog()
    if not cards:
        return
    with st.container(key='dataset_gallery'):
        st.subheader('Warehouse gallery', anchor=False)
        for column, (name, card) in zip(st.columns(len(cards)), cards.items(), strict=True):
            with column.container(border=True, key=f'surface_gallery_{name}'):
                st.image(card.preview, width='stretch')
                st.html(f'<p class="swarm-gallery-title">{escape(name)}</p>'
                        f'<p class="swarm-gallery-meta">{card.width} × {card.height} · {card.floor:,} free<br>'
                        f'{card.blocked:,} blocked · {card.scenarios} scenario files</p>')
                selected = current == name
                st.button('Selected' if selected else 'Inspect layout', key=f'gallery_{name}', disabled=selected,
                          type='primary' if selected else 'secondary', width='stretch',
                          help=f'Select the {name} warehouse', on_click=_select_map, args=(name, card))
