"""Resolve stock Bambu Studio presets using only the installed slicer and Python."""
import json
import re
import subprocess
import tempfile
from pathlib import Path


def _profile_dir(studio):
    for root in (studio.parent.parent / 'Resources', studio.parent / 'resources',
                 studio.parent.parent / 'share' / 'BambuStudio' / 'resources',
                 studio.parent.parent / 'share' / 'bambu-studio' / 'resources'):
        path = root / 'profiles' / 'BBL'
        if (path / 'machine').is_dir():
            return path
    raise FileNotFoundError('No bundled BBL profiles beside this Bambu Studio executable.')


def _resolve(folder, name, stack=()):
    """Flatten BBL inheritance and the templates included at each level."""
    if name in stack or Path(name).name != name:
        raise ValueError(f'Invalid BBL preset reference {name!r}')
    data = json.loads((folder / (name + '.json')).read_text(encoding='utf-8-sig'))
    parent = data.pop('inherits', None)
    chain = stack + (name,)
    merged = _resolve(folder, parent, chain) if parent else {}
    for template in data.pop('include', []):
        part = _resolve(folder, template, chain)
        for key in ('type', 'name', 'from', 'instantiation', 'setting_id'):
            part.pop(key, None)
        merged.update(part)
    merged.update(data)
    return merged


def build_profiles(model, colors, studio, workdir):
    """Return Metadata/project_settings.config. Does not read user presets or send jobs."""
    models = {'H2C': 'H2C', 'A1': 'A1', 'X1C': 'X1 Carbon', 'P1S': 'P1S'}
    if model not in models or not 1 <= len(colors) <= 3:
        raise ValueError('Choose H2C, A1, P1S or X1C, and one to three PLA colors.')
    if any(not re.fullmatch(r'#[0-9a-fA-F]{6}', color) for color in colors):
        raise ValueError('Expected #RRGGBB filament colors.')
    studio = Path(studio).resolve(strict=True)
    folder = _profile_dir(studio)
    n = len(colors)
    dual = model == 'H2C'
    machine = _resolve(folder / 'machine', f'Bambu Lab {models[model]} 0.4 nozzle')
    # P1S shares the stock X1C process, but has its own machine and PLA profiles.
    process_key = 'X1C' if model == 'P1S' else model
    material_key = 'P1S 0.4 nozzle' if model == 'P1S' else model
    process = _resolve(folder / 'process', f'0.16mm High Quality @BBL {process_key}')
    filament = _resolve(folder / 'filament', f'Bambu PLA Basic @BBL {material_key}')
    for preset in (process, filament):
        if preset.get('compatible_printers') and machine['name'] not in preset['compatible_printers']:
            raise ValueError(f"{preset['name']} is incompatible with {machine['name']}")
    # Use the installed CLI to expand each filament's per-extruder arrays.
    Path(workdir).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=workdir) as tmp:
        tmp = Path(tmp).resolve()
        for name, data in [('machine', machine), ('process', process), ('filament', filament)]:
            (tmp / (name + '.json')).write_text(json.dumps(data), encoding='utf-8')
        (tmp / 'data').mkdir()
        args = [str(studio), '--datadir', str(tmp / 'data'), '--outputdir', str(tmp),
                '--load-settings', 'machine.json;process.json', '--load-filaments',
                ';'.join(['filament.json'] * n), '--export-settings', str(tmp / 'full.json')]
        proc = subprocess.run(args, cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, errors='replace', timeout=90)
        if proc.returncode or not (tmp / 'full.json').is_file():
            raise RuntimeError('Profile expansion failed: ' + proc.stdout[-1200:])
        cfg = json.loads((tmp / 'full.json').read_text(encoding='utf-8-sig'))
    if (cfg.get('printer_settings_id') != machine['name'] or
            cfg.get('filament_settings_id') != [filament['name']] * n or
            cfg.get('print_settings_id') != process['name'] or
            not cfg.get('machine_start_gcode') or not cfg.get('machine_end_gcode')):
        raise RuntimeError('The installed Bambu Studio did not resolve the requested presets.')
    changes = dict(enable_support='1', support_type='tree(auto)', support_style='tree_organic',
                   support_on_build_plate_only='1', support_threshold_angle='40',
                   brim_type='outer_only', brim_width='5', wall_loops='3',
                   sparse_infill_density='20%', sparse_infill_pattern='gyroid',
                   enable_prime_tower='1' if n > 1 else '0')
    cfg.update(changes)
    cfg['different_settings_to_system'] = [';'.join(sorted(k for k in changes
        if process.get(k) != changes[k]))] + [''] * (n + 1)
    # Filament maps use one-based extruder IDs. Hotend slots use zero-based IDs.
    heads = 2 if dual else 1
    mapping = (['2'] if n == 1 else ['1', '2', '2'][:n]) if dual else ['1'] * n
    cfg.update(curr_bed_type='Textured PEI Plate', filament_colour=list(colors),
               filament_map_mode='Auto For Flush', filament_map=mapping,
               filament_map_2=list(mapping), filament_volume_map=['0'] * n,
               filament_nozzle_map=[str(int(i) - 1) for i in mapping],
               extruder_nozzle_count=['1'] * heads, extruder_nozzle_diameter=['0.4'] * heads,
               extruder_nozzle_volume_type=['Standard'] * heads,
               extruder_nozzle_slot=[str(i) for i in range(heads)],
               extruder_nozzle_stats=['Standard#1'] * heads,
               flush_volumes_matrix=['0' if i == j else '350' for i in range(n) for j in range(n)] * heads,
               flush_volumes_vector=['175'] * (2 * n * heads),
               flush_multiplier=['1'] * heads, flush_multiplier_fast=['1.2'] * heads,
               wipe_tower_x=['48' if dual else '30'], wipe_tower_y=['247' if dual else '196'])
    for key in ('filament_is_mixed', 'filament_mixed_components', 'filament_mixed_gradient',
                'filament_mixed_gradient_curve', 'filament_mixed_gradient_per_part',
                'filament_mixed_gradient_range', 'filament_mixed_sublayer_ratios'):
        if key in cfg and len(cfg[key]) == 1:
            cfg[key] = cfg[key] * n
    return cfg
