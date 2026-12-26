"""Build the dark SWARM display SVG around the original, unchanged PNG."""

from base64 import b64encode
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIEWBOX = '126 100 1162 930'


def main() -> None:
    original = b64encode((ROOT / 'SWARM Logo.png').read_bytes()).decode('ascii')
    # Row 820 is the transparent gap between the robots and the lettering.
    # The lettering layer changes RGB only. Source alpha and all robot pixels are kept.
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VIEWBOX}" role="img" aria-labelledby="swarm-title">
  <title id="swarm-title">SWARM</title>
  <defs>
    <image id="artwork" width="1414" height="1113" href="data:image/png;base64,{original}"/>
    <clipPath id="emblem"><rect width="1414" height="820"/></clipPath>
    <clipPath id="wordmark"><rect y="820" width="1414" height="293"/></clipPath>
    <filter id="lettering" color-interpolation-filters="sRGB">
      <feColorMatrix type="matrix" values="0 0 0 0 .91  0 0 0 0 .96  0 0 0 0 1  0 0 0 1 0"/>
    </filter>
  </defs>
  <use href="#artwork" clip-path="url(#emblem)"/>
  <g clip-path="url(#wordmark)"><use href="#artwork" filter="url(#lettering)"/></g>
</svg>
'''
    destination = ROOT / 'static' / 'swarm-dark.svg'
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(svg, encoding='utf-8')


if __name__ == '__main__':
    main()
