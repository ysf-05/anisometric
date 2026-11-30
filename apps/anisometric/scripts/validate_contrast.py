"""Check semantic text-token contrast for the six provisional appearances."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CSS = ROOT / 'apps/anisometric/src/styles.css'
blocks = re.findall(r':root([^{}]*)\{([^{}]*)\}', CSS.read_text())


def luminance(colour):
    value = colour.lstrip('#')
    if len(value) == 3:
        value = ''.join(c * 2 for c in value)
    rgb = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
    return sum(v * w for v, w in zip(linear, (.2126, .7152, .0722), strict=True))


checks = []
for theme in ('light', 'dark'):
    for accent in ('forest', 'blue', 'violet'):
        tokens = {}
        for selector, body in blocks:
            attributes = re.findall(r'\[data-(theme|accent)="([^"]+)"\]', selector)
            if all(value == {'theme': theme, 'accent': accent}[key] for key, value in attributes):
                tokens.update(re.findall(r'--([\w-]+):\s*(#[0-9a-fA-F]+)\s*;', body))
        for foreground, background in [('fg', 'bg'), ('muted', 'bg'), ('accent-text', 'bg'), ('warning', 'warning-bg'), ('on-accent', 'accent')]:
            values = [luminance(tokens[name]) for name in (foreground, background)]
            ratio = (max(values) + .05) / (min(values) + .05)
            checks.append({'theme': theme, 'accent': accent, 'pair': foreground + '/' + background,
                           'foreground': tokens[foreground], 'background': tokens[background],
                           'contrast_ratio': ratio, 'passes_AA_normal_text': ratio >= 4.5})
assert len(checks) == 30 and all(check['passes_AA_normal_text'] for check in checks)
receipt = {'passed': True, 'CSS_sha256': hashlib.sha256(CSS.read_bytes()).hexdigest(),
           'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'checks': checks,
           'method': 'WCAG relative luminance of exact CSS semantic text tokens with matching theme/accent cascade; not a complete rendered accessibility audit'}
(ROOT / 'results/milestone8a/contrast.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
print(f'30 token pairs pass; minimum ratio {min(check["contrast_ratio"] for check in checks):.3f}:1')
