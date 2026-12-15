#!/usr/bin/env python3
"""Build and preflight one line-art invocation. Never call a model or render an image.

Only the exposed image_gen.imagegen interface is implemented. Geometry metadata is
checked as evidence, never promoted to a native control by a label or an attestation.
Python 3 + Pillow; source files, masks and case records are read-only.
"""
import argparse
import copy
import hashlib
import io
import json
import math
from pathlib import Path
import re
import struct
import sys

SCHEMA = 'lineart-hybrid/2.1'
TOOL = 'image_gen.imagegen'
TASKS = {'create', 'convert', 'repair', 'relight', 'prompt'}
DOMAINS = {'architecture', 'interior', 'industrial', 'natural'}
MAPS = {'depth', 'normal', 'mask'}
REQUESTABLE = MAPS | {'seed', 'exact-aspect'}
PAYLOAD_KEYS = {'prompt', 'referenced_image_paths', 'num_last_images_to_include', 'transparent_background'}
CAPABILITIES = {
    'tool': TOOL,
    'basis': 'exposed tool argument schema; recheck the live declaration before invoking',
    'fields': sorted(PAYLOAD_KEYS),
    'reference_mechanisms': 'local paths OR recent-image count, never both',
    'native_geometry_controls': [],
    'native_mask': False,
    'native_seed': False,
    'native_aspect_or_size': False,
    'strict_outside_mask_preservation': False,
    'planner_reference_binding': 'verified local paths only; recent history cannot be byte-verified here',
    'semantic_structure_guide': 'one source-registered visual guide may follow the authoritative original image',
    'semantic_finish_reference': 'one approved independent line-finish reference may follow the original, mutually exclusive with a structure guide',
    'execution': 'not-called',
}


class Invalid(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code


def require(condition, code, detail):
    if not condition:
        raise Invalid(code, detail)


def obj(value, name, required=(), optional=()):
    require(isinstance(value, dict), 'invalid-schema', name + ' must be an object.')
    wrong = (set(required) - value.keys()) | (value.keys() - set(required) - set(optional))
    require(not wrong, 'invalid-schema', name + ' missing/unknown fields: ' + ', '.join(sorted(wrong)))
    return value


def text(value, name, limit=600):
    require(isinstance(value, str) and value.strip() and len(value) <= limit
            and not any(ord(c) < 32 for c in value), 'invalid-text', name + ' must be a nonempty short single line.')
    return value.strip()


def strings(value, name, low=0, high=8):
    require(isinstance(value, list) and low <= len(value) <= high, 'invalid-schema', name + ' has an invalid number of entries.')
    return [text(x, name, 240) for x in value]


def sha(value, name):
    require(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value), 'invalid-hash', name + ' needs a lowercase SHA256.')
    return value


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    def pairs(entries):
        result = {}
        for key, value in entries:
            require(key not in result, 'duplicate-json-key', 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=pairs)


def bound_file(record, directory, name):
    path = (Path(directory) / text(record.get('path'), name + '.path', 4096)).resolve()
    expected = sha(record.get('sha256'), name + '.sha256')
    require(path.is_file(), 'missing-file', name + ' does not name a real local file.')
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, 'changed-file', name + ' bytes do not match its SHA256.')
    return {'path': str(path), 'sha256': expected}, raw


def image_record(record, directory, name):
    from PIL import Image
    bound, raw = bound_file(record, directory, name)
    with Image.open(io.BytesIO(raw)) as im:
        require(getattr(im, 'n_frames', 1) == 1, 'multiframe-source', name + ' must be a single image.')
        im.load()
        require(im.getexif().get(274, 1) == 1, 'noncanonical-orientation',
                name + ' has an EXIF rotation/mirror; explicitly normalize and rebind source/guide/control hashes before planning.')
        transparent = 'transparency' in im.info or ('A' in im.getbands() and im.getchannel('A').getextrema()[0] < 255)
        width, height = im.size
        bound.update(canvas=[width, height], crop=[0, 0, width, height], mode=im.mode, transparent=transparent)
        if im.mode == 'RGB':
            bound['pixel_sha256'] = hashlib.sha256(b'RGB8\0' + struct.pack('>II', width, height) + im.tobytes()).hexdigest()
        if im.mode == 'L':
            hist = im.histogram()
            bound['binary'] = sum(hist[1:255]) == 0
            bound['white_fraction'] = hist[255] / (width * height)
    return bound


def validate_scene(value):
    obj(value, 'scene', ('domain', 'brief', 'camera', 'aspect', 'landmarks', 'geometry'), ('invariants',))
    require(value['domain'] in DOMAINS, 'unsupported-domain', 'Use an unoccupied architecture, interior, industrial or natural scene.')
    ratio = value['aspect']
    require(isinstance(ratio, list) and len(ratio) == 2 and all(type(x) is int and 1 <= x <= 100 for x in ratio),
            'invalid-aspect', 'scene.aspect must contain two positive integers <=100.')
    return {'domain': value['domain'], 'brief': text(value['brief'], 'scene.brief'),
            'camera': text(value['camera'], 'scene.camera'), 'aspect': ratio,
            'landmarks': strings(value['landmarks'], 'scene.landmarks', 1),
            'geometry': strings(value['geometry'], 'scene.geometry', 1),
            'invariants': strings(value.get('invariants', []), 'scene.invariants')}


def validate_source(value, mode, scene, directory):
    if mode == 'create':
        require(value is None, 'create-with-reference', 'Create must omit source/history images; use convert for a real reference.')
        return None
    obj(value, 'evidence.source', ('id', 'path', 'sha256', 'role'), ('review_status',))
    role = {'convert': 'original', 'repair': 'historical-best', 'relight': 'lineart'}[mode]
    require(value['role'] == role, 'wrong-source-role', 'Expected source role: ' + role)
    status = value.get('review_status', 'unreviewed')
    require(status in {'unreviewed', 'pass', 'provisional'}, 'rejected-source', 'Rejected or invalid sources cannot be used as an edit base.')
    if mode == 'relight':
        require(status in {'pass', 'provisional'}, 'unreviewed-layout', 'Relight requires an explicitly reviewed line-art layout.')
    source = image_record(value, directory, 'source')
    source.update(id=text(value['id'], 'source.id', 100), role=role, review_status=status)
    width, height = source['canvas']
    require(abs((width / height) / (scene['aspect'][0] / scene['aspect'][1]) - 1) <= .005,
            'source-aspect-mismatch', 'The source crop/aspect must match the preserved shot; no implicit resize or crop is allowed.')
    return source


def verify_best(record, source, scene, case, directory):
    require(source['mode'] == 'RGB', 'unsupported-best-raster',
            'Historical repair gates require opaque RGB; rejected-pixel identity is defined only in that domain.')
    obj(record, 'evidence.best_state', ('path', 'sha256'))
    bound, _ = bound_file(record, directory, 'best_state')
    state = read_json(bound['path'])
    require(isinstance(state, dict) and state.get('schema') in (2, 3) and state.get('case') == case,
            'wrong-best-case', 'The historical-best state must name this case and a supported state schema.')
    best = state.get('best')
    require(isinstance(best, dict) and best.get('status') in {'pass', 'provisional'}, 'unapproved-best', 'The state has no usable historical best.')
    folder = Path(bound['path']).parent

    def snapshot(entry, label):
        require(isinstance(entry, dict), 'missing-snapshot', 'Missing immutable ' + label)
        current = image_record(entry, folder, label)
        require(Path(current['path']).parent == (folder / 'approved').resolve(), 'wrong-snapshot-path', label + ' must be an approved snapshot.')
        return current

    current = snapshot(best, 'best')
    require(current['path'] == source['path'] and current['sha256'] == source['sha256'],
            'not-historical-best', 'The source is not the current historical-best snapshot.')
    require(source['review_status'] in {'unreviewed', best['status']}, 'best-status-mismatch', 'Source review status conflicts with best state.')
    history = state.get('history')
    require(isinstance(history, list) and all(isinstance(x, dict) for x in history), 'invalid-history', 'The best state must contain its history.')
    for event in history:
        if event.get('decision') == 'rejected':
            require(event.get('candidate_sha256') != source['sha256'] and
                    (not source.get('pixel_sha256') or event.get('candidate_pixel_sha256') != source['pixel_sha256']),
                    'rejected-base', 'A rejected candidate cannot become the repair base by relabeling or re-encoding it.')
    original = None
    if state['schema'] == 3:
        initial = snapshot(state.get('initial'), 'initial')
        original = snapshot(state['source'], 'original') if state.get('source') is not None else initial
        original['role'] = 'immutable-original' if state.get('source') is not None else 'immutable-create-baseline'
        contract = folder / 'shot-contract.json'
        require(contract.is_file() and digest(contract) == state.get('contract_sha256'), 'changed-shot-contract', 'The locked shot contract is missing or changed.')
        locked = read_json(contract)
        require(locked.get('case') == case, 'wrong-shot-case', 'The locked shot contract names another case.')
        checks = {'brief': 'scene', 'camera': 'camera', 'aspect': 'aspect', 'landmarks': 'landmarks', 'geometry': 'geometry', 'invariants': 'preserve'}
        require(all(scene[k] == locked.get(old, [] if old == 'preserve' else None) for k, old in checks.items()),
                'changed-repair-shot', 'A repair cannot replace the locked brief, camera, aspect, landmarks, geometry or invariants.')
    else:
        require(state.get('brief') == scene['brief'], 'changed-repair-brief', 'Repair brief differs from the legacy locked brief.')
    source['review_status'] = best['status']
    return {**bound, 'schema': state['schema'], 'case': case, 'best_sha256': best['sha256'],
            'best_status': best['status'], 'history_entries': len(history), 'comparison_original': original,
            'verification': 'file/record consistency only; no new visual acceptance or promotion'}


def verify_control(value, source, directory):
    obj(value, 'control', ('kind', 'path', 'sha256', 'source_id', 'source_sha256', 'canvas', 'crop', 'alignment', 'convention'),
        ('confidence', 'calibration'))
    kind = value['kind']
    require(kind in MAPS, 'unknown-control-map', 'Only depth, normal and mask evidence are understood.')
    require(source is not None, 'control-without-source', 'A control map needs a real source with byte identity.')
    require(value['source_id'] == source['id'] and value['source_sha256'] == source['sha256'],
            'control-source-mismatch', kind + ' is not bound to this source ID and hash.')
    bound = image_record(value, directory, kind)
    require(bound['canvas'] == value['canvas'] == source['canvas'] and bound['crop'] == value['crop'] == source['crop'],
            'control-not-aligned', kind + ' must use exactly the same raster canvas and full-frame crop as the source.')
    alignment = obj(value['alignment'], 'control.alignment', ('method', 'same_camera', 'evidence'))
    require(alignment['method'] in {'shared-render', 'registered'} and alignment['same_camera'] is True,
            'control-not-aligned', kind + ' needs an explicit same-camera alignment record.')
    text(alignment['evidence'], 'control.alignment.evidence')
    convention = value['convention']
    if kind == 'depth':
        obj(convention, 'depth.convention', ('type', 'polarity', 'units', 'encoding', 'invalid_values'))
        require(convention['type'] in {'metric-depth', 'relative-depth', 'inverse-depth'} and
                convention['polarity'] in {'near-bright', 'near-dark'}, 'unknown-depth-convention', 'Depth type and polarity are required.')
        require(bound['mode'] in {'L', 'I', 'I;16', 'I;16B', 'F'}, 'unsupported-depth-raster', 'Use a scalar depth raster, not a colorized preview.')
        for key in ('units', 'encoding', 'invalid_values'):
            text(convention[key], 'depth.' + key)
    elif kind == 'normal':
        obj(convention, 'normal.convention', ('space', 'axes', 'handedness', 'encoding', 'invalid_values'))
        require(convention['space'] in {'world', 'camera', 'object'} and convention['handedness'] in {'right-handed', 'left-handed'},
                'unknown-normal-convention', 'Normal space and handedness must be explicit.')
        obj(convention['axes'], 'normal.axes', ('x', 'y', 'z'))
        for key in ('x', 'y', 'z'):
            text(convention['axes'][key], 'normal.axis.' + key)
        for key in ('encoding', 'invalid_values'):
            text(convention[key], 'normal.' + key)
        require(bound['mode'] == 'RGB', 'unsupported-normal-raster', 'This metadata checker accepts an RGB normal raster only.')
    else:
        obj(convention, 'mask.convention', ('polarity',))
        require(convention['polarity'] == 'white-edit', 'unsupported-mask-convention', 'Use a binary white-edit permission mask.')
        require(bound['mode'] == 'L' and bound.get('binary') and 0 < bound.get('white_fraction', 0) <= .25,
                'invalid-local-mask', 'Repair mask must be binary L, nonempty and cover at most 25% of this canvas.')
    if kind != 'mask':
        confidence = obj(value.get('confidence'), kind + '.confidence', ('value', 'basis'))
        number = confidence['value']
        require(number is None or (type(number) in (int, float) and math.isfinite(number) and 0 <= number <= 1),
                'invalid-confidence', 'Confidence is a number from 0 to 1, or null when unknown.')
        text(confidence['basis'], kind + '.confidence.basis')
        calibration = obj(value.get('calibration'), kind + '.calibration', ('status', 'evidence'))
        require(calibration['status'] in {'calibrated', 'relative', 'uncalibrated'}, 'invalid-calibration', 'Declare calibrated, relative or uncalibrated evidence.')
        text(calibration['evidence'], kind + '.calibration.evidence')
    return {**copy.deepcopy(value), **bound, 'verification': 'hash/dimensions/metadata checked; spatial alignment and calibration remain recorded attestations',
            'native_applied': False}


def verify_guide(value, source, directory):
    obj(value, 'structure_guide', ('id', 'path', 'sha256', 'role', 'source_id', 'source_sha256',
                                 'canvas', 'crop', 'alignment', 'review_status', 'review_evidence'))
    require(value['role'] == 'visual_structure_guide' and value['review_status'] == 'structure-reviewed',
            'unreviewed-or-rejected-guide', 'Only an explicitly reviewed visual structure guide is allowed; never a rejected candidate.')
    require(value['source_id'] == source['id'] and value['source_sha256'] == source['sha256'],
            'guide-source-mismatch', 'The guide must be bound to the authoritative original ID and SHA256.')
    guide = image_record(value, directory, 'structure_guide')
    require(guide['sha256'] != source['sha256'] and guide['path'] != source['path'],
            'duplicate-guide', 'The guide must be a distinct, reviewed structural reference.')
    require(guide['canvas'] == value['canvas'] == source['canvas'] and guide['crop'] == value['crop'] == source['crop'],
            'guide-not-aligned', 'The visual guide must share the original canvas and full-frame crop.')
    alignment = obj(value['alignment'], 'guide.alignment', ('method', 'same_camera', 'evidence'))
    require(alignment['method'] in {'manual-source-trace', 'shared-render', 'registered'} and alignment['same_camera'] is True,
            'guide-not-aligned', 'A same-camera source registration record is required.')
    text(alignment['evidence'], 'guide.alignment.evidence')
    text(value['review_evidence'], 'guide.review_evidence')
    text(value['id'], 'guide.id', 100)
    return {**copy.deepcopy(value), **guide, 'semantic_reference': True, 'native_control': False,
            'verification': 'hash/dimensions/metadata checked; manual structural review and registration are attestations, not a geometry lock',
            'authority': 'guide only; the original image governs scene geometry'}


def verify_finish_reference(value, source, directory):
    obj(value, 'finish_reference', ('id', 'path', 'sha256', 'role', 'review_status', 'review_evidence', 'history_state'))
    require(value['role'] == 'line_finish_reference' and value['review_status'] == 'finish-reviewed',
            'unreviewed-or-rejected-finish', 'Only an explicitly reviewed line-finish reference is allowed; never a rejected candidate.')
    ref_id = text(value['id'], 'finish_reference.id', 100)
    text(value['review_evidence'], 'finish_reference.review_evidence')
    reference = image_record(value, directory, 'finish_reference')
    require(ref_id != source['id'] and reference['sha256'] != source['sha256'] and reference['path'] != source['path'],
            'duplicate-finish-reference', 'The finish reference must be separate from the authoritative original.')
    require(reference['mode'] == 'RGB', 'unsupported-finish-raster', 'The historical finish gate uses opaque RGB pixel identity.')
    history_record = obj(value['history_state'], 'finish_reference.history_state', ('path', 'sha256'))
    bound, _ = bound_file(history_record, directory, 'finish_reference.history_state')
    state = read_json(bound['path'])
    require(isinstance(state, dict) and state.get('schema') in (2, 3) and isinstance(state.get('case'), str),
            'invalid-finish-history', 'The finish reference needs a real historical-best state.')
    best = state.get('best')
    require(isinstance(best, dict) and best.get('status') in {'pass', 'provisional'},
            'unapproved-finish-reference', 'The reference must be an approved or provisional historical best.')
    folder = Path(bound['path']).parent
    current = image_record(best, folder, 'finish_best')
    require(Path(current['path']).parent == (folder / 'approved').resolve() and
            current['path'] == reference['path'] and current['sha256'] == reference['sha256'],
            'not-approved-finish-reference', 'A renamed candidate cannot substitute for the actual approved historical-best snapshot.')
    history = state.get('history')
    require(isinstance(history, list) and all(isinstance(event, dict) for event in history),
            'invalid-finish-history', 'The finish state must retain its review history.')
    for event in history:
        if event.get('decision') == 'rejected':
            require(event.get('candidate_sha256') != reference['sha256'] and
                    event.get('candidate_pixel_sha256') != reference['pixel_sha256'],
                    'rejected-finish-reference', 'A rejected candidate cannot be relabelled as a finish reference.')
    return {**copy.deepcopy(value), **reference,
            'history_state': {**bound, 'case': state['case'], 'best_status': best['status'], 'best_sha256': best['sha256']},
            'semantic_reference': True, 'native_control': False,
            'verification': 'file/current-best/rejection history checked; the specific finish review remains an attestation',
            'authority': 'stroke quality, density and line hierarchy only; no scene content, composition or geometry authority'}


def compile_prompt(mode, scene, drawing, has_guide=False, has_finish_reference=False):
    task = {
        'create': 'Create one new unoccupied environment line drawing from this brief.',
        'convert': 'Convert the attached original environment into a structural line drawing; preserve its visible design.',
        'repair': 'Propose one refinement of the attached historical-best line drawing, focused on the stated defect.',
        'relight': 'Render the attached line-art layout with the stated materials and light while preserving the shot.',
    }[mode]
    if has_guide:
        task += (' Image 1 is the authoritative original. Image 2 is a registered visual structure guide for line selection only. '
                 'Resolve any disagreement in favor of the original; do not treat guide omissions or errors as scene truth.')
    if has_finish_reference:
        task += (' Image 1 is the sole authority for scene content, composition, camera and geometry. '
                 'Image 2 is an independent line-finish reference: borrow only stroke quality, line density and line-weight hierarchy. '
                 'Do not inherit its composition, objects, scenery or geometric shapes.')
    shape = [scene['brief'], 'Camera: ' + scene['camera'] + f"; aspect {scene['aspect'][0]}:{scene['aspect'][1]}.",
             'Landmarks: ' + '; '.join(scene['landmarks']) + '.', 'Connections: ' + '; '.join(scene['geometry']) + '.']
    if mode != 'create':
        shape.append('Keep the source crop, camera, scale, object positions and visible occlusion order.')
    if scene['invariants']:
        shape.append('Preserve: ' + '; '.join(scene['invariants']) + '.')
    if mode == 'relight':
        lines = 'Resolve guide strokes into physical edges for a photographic finish; retain outlines only if the requested finish requires them.'
        change = drawing['look']
    else:
        lines = ('Select silhouettes, occlusion boundaries, physical plane breaks, supports and useful joints. '
                 'Use clean black strokes with selective line weight, open white material interiors and less repetition with distance. ')
        lines += ('Retain identity-defining construction seams and selected ornament.' if drawing['profile'] == 'design-detail'
                  else 'Keep broad planes open; draw only details that explain structure and material divisions.')
        change = drawing.get('change', 'Translate only the depiction into structural linework.' if mode == 'convert' else 'Establish this single shot.')
    exclusions = ['people or figures', 'unrelated objects', 'captions, panels or UI']
    if mode != 'relight':
        exclusions += ['tonal shading, hatching or fills', 'lighting/reflection edges and texture noise']
    exclusions += drawing['exclusions']
    return '\n\n'.join(['TASK\n' + task, 'SCENE AND GEOMETRY\n' + '\n'.join(shape),
                        'LINE RULES\n' + lines, 'SINGLE CHANGE\n' + change,
                        'EXCLUSIONS\nNo ' + '; '.join(exclusions) + '. Return one standalone scene image.'])


def _plan(request, directory):
    obj(request, 'request', ('schema', 'case', 'task', 'scene', 'evidence', 'drawing'), ('prompt_for',))
    require(request['schema'] == SCHEMA, 'unsupported-schema', 'Expected ' + SCHEMA)
    case = text(request['case'], 'case', 80)
    require(re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}', case), 'invalid-case', 'Use a stable lowercase case ID.')
    task = request['task']
    require(task in TASKS, 'unsupported-task', 'Unsupported task.')
    mode = request.get('prompt_for', 'create') if task == 'prompt' else task
    require(mode in TASKS - {'prompt'} and (task == 'prompt' or 'prompt_for' not in request), 'invalid-prompt-target', 'prompt_for belongs only to a prompt task.')
    scene = validate_scene(request['scene'])
    evidence = obj(request['evidence'], 'evidence', (), ('source', 'structure_guide', 'finish_reference', 'best_state', 'controls', 'requested_controls', 'fallback'))
    drawing = obj(request['drawing'], 'drawing', (), ('profile', 'change', 'look', 'exclusions', 'transparent_background', 'strict_local'))
    drawing = copy.deepcopy(drawing)
    drawing['exclusions'] = strings(drawing.get('exclusions', []), 'drawing.exclusions', 0, 5)
    if mode == 'relight':
        require('profile' not in drawing and 'change' not in drawing, 'wrong-drawing-task', 'Relight uses look, not a line-art profile or repair change.')
        drawing['look'] = text(drawing.get('look'), 'drawing.look')
    else:
        require('look' not in drawing, 'wrong-drawing-task', 'look belongs only to relight.')
        drawing['profile'] = drawing.get('profile', 'structural')
        require(drawing['profile'] in {'structural', 'design-detail'}, 'invalid-profile', 'Unknown line profile.')
        if mode == 'repair':
            drawing['change'] = text(drawing.get('change'), 'drawing.change', 320)
        else:
            require('change' not in drawing and 'strict_local' not in drawing, 'wrong-drawing-task', 'change/strict_local belong only to repair.')
    require('strict_local' not in drawing or (mode == 'repair' and type(drawing['strict_local']) is bool), 'invalid-locality', 'strict_local must be a repair boolean.')
    source = validate_source(evidence.get('source'), mode, scene, directory)
    require(not ('structure_guide' in evidence and 'finish_reference' in evidence),
            'conflicting-secondary-reference', 'Choose one structural guide OR one independent finish reference; their roles must stay distinct.')
    require('structure_guide' not in evidence or mode == 'convert', 'wrong-guide-task', 'A visual structure guide is supported only for original-source conversion.')
    guide = verify_guide(evidence['structure_guide'], source, directory) if 'structure_guide' in evidence else None
    require('finish_reference' not in evidence or mode == 'convert', 'wrong-finish-task', 'A finish reference is supported only for original-source conversion.')
    finish_reference = verify_finish_reference(evidence['finish_reference'], source, directory) if 'finish_reference' in evidence else None
    best = verify_best(evidence.get('best_state'), source, scene, case, directory) if mode == 'repair' else None
    require(mode == 'repair' or 'best_state' not in evidence, 'unexpected-history', 'History is review data, not a reference for this task.')
    drawing['transparent_background'] = drawing.get('transparent_background', source['transparent'] if source else False)
    require(type(drawing['transparent_background']) is bool, 'invalid-transparency', 'transparent_background must be a boolean.')
    fallback = evidence.get('fallback', 'block')
    require(fallback in {'block', 'semantic-candidate'}, 'invalid-fallback', 'Use block or explicit semantic-candidate fallback.')
    requested = strings(evidence.get('requested_controls', []), 'evidence.requested_controls', 0, len(REQUESTABLE))
    require(len(set(requested)) == len(requested) and set(requested) <= REQUESTABLE, 'unknown-control-request', 'Unsupported or repeated requested control.')
    controls = evidence.get('controls', [])
    require(isinstance(controls, list), 'invalid-controls', 'controls must contain real evidence records, not control-name strings.')
    checked, issues, kinds = [], [], set()
    for value in controls:
        require(isinstance(value, dict) and value.get('kind') in MAPS and value['kind'] not in kinds,
                'invalid-controls', 'Each control needs one unique depth, normal or mask evidence record.')
        kind = value['kind']
        kinds.add(kind)
        try:
            checked.append(verify_control(value, source, directory))
        except (Invalid, OSError, ValueError) as error:
            if mode == 'repair' and kind == 'mask':
                raise
            issues.append({'code': getattr(error, 'code', 'invalid-control-file'), 'control': kind, 'detail': str(error)})
    if mode == 'create':
        require(not controls, 'create-with-control-source', 'Source-derived controls require a separate convert request with a real original/blockout.')
    if mode == 'repair':
        require(any(x['kind'] == 'mask' for x in checked), 'missing-repair-mask', 'Repair needs a real aligned permission mask for later locality review.')
        if 'mask' not in requested:
            requested.append('mask')
        issues.append({'code': 'strict-local-edit-unavailable', 'detail': 'imagegen has no native mask or exact outside-mask guarantee; only a semantic repair candidate is possible.'})
    valid_kinds = {x['kind'] for x in checked}
    for kind in requested:
        if kind in MAPS and kind not in valid_kinds:
            issues.append({'code': 'requested-control-missing', 'control': kind, 'detail': 'No valid source-bound evidence is available.'})
        issues.append({'code': 'native-control-unavailable', 'control': kind, 'detail': TOOL + ' has no compatible typed field for this control.'})
    blocked = bool(issues) and (fallback == 'block' or drawing.get('strict_local', False))
    status = 'blocked' if blocked else 'candidate' if issues else 'ready'
    route = ('none' if blocked else 'source-plus-guide-semantic' if guide else 'source-plus-finish-semantic'
             if finish_reference else 'source-bound-semantic' if source else 'direct')
    prompt = compile_prompt(mode, scene, drawing, bool(guide), bool(finish_reference))
    payload = {'prompt': prompt, 'transparent_background': drawing['transparent_background']}
    if source:
        payload['referenced_image_paths'] = [source['path']]
    if guide:
        payload['referenced_image_paths'].append(guide['path'])
    if finish_reference:
        payload['referenced_image_paths'].append(finish_reference['path'])
    if task == 'prompt' and not blocked:
        status = 'prompt-only'
    invocation = None if blocked or task == 'prompt' else {'tool': TOOL, 'arguments': payload}
    return {'schema': SCHEMA, 'case': case, 'task': task, 'prompt_for': mode if task == 'prompt' else None,
            'status': status, 'actual_route': route, 'scene': scene,
            'evidence': {'source': source, 'structure_guide': guide, 'finish_reference': finish_reference,
                         'best_state': best, 'controls': checked, 'requested_controls': requested,
                         'applied_controls': [], 'fallback': fallback}, 'drawing': drawing,
            'diagnostics': issues, 'prompt': prompt, 'invocation': invocation,
            'execution': {'status': 'not-called', 'geometry_executed': False, 'strict_locality_verified': False},
            'limits': ['File hashes prove identity, not image conditioning or visual correctness.',
                       'A visual structure guide is a semantic image attachment, never a native depth/normal/ControlNet input or a geometric truth source.',
                       'An independent finish reference contributes line treatment only; semantic conditioning cannot guarantee freedom from content or composition drift.',
                       'Aspect is a prompt instruction; the exposed tool has no typed size/aspect field.',
                       'Inspect the source before an edit; re-run preflight against current bytes immediately before calling.',
                       'A candidate must pass separate visual, source-fidelity and locality gates before promotion.']}


def build_plan(request, directory='.'):
    """Return a reviewable plan, including explicit blocked results; perform no writes."""
    try:
        result = _plan(request, directory)
    except (Invalid, OSError, ValueError, TypeError, KeyError, ImportError) as error:
        result = {'schema': SCHEMA, 'status': 'blocked', 'actual_route': 'none', 'invocation': None,
                  'execution': {'status': 'not-called', 'geometry_executed': False, 'strict_locality_verified': False},
                  'diagnostics': [{'code': getattr(error, 'code', 'invalid-input'), 'detail': str(error)}]}
    result['request_sha256'] = hashlib.sha256(json.dumps(request, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return result


def validate_payload(payload, plan):
    """Validate the exact arguments, never merely a plausible source name or prompt."""
    obj(payload, 'payload', ('prompt', 'transparent_background'), PAYLOAD_KEYS - {'prompt', 'transparent_background'})
    require(isinstance(payload['prompt'], str) and payload['prompt'].strip(), 'empty-prompt', 'The actual tool prompt must be nonempty.')
    require(type(payload['transparent_background']) is bool, 'invalid-transparency', 'The actual transparency flag must be boolean.')
    require(not ('referenced_image_paths' in payload and 'num_last_images_to_include' in payload),
            'conflicting-references', 'Local references and recent-image count are mutually exclusive.')
    require(plan.get('invocation') is not None and plan.get('status') in {'ready', 'candidate'},
            'no-callable-plan', 'A blocked or prompt-only plan cannot authorize an image call.')
    require(payload == plan['invocation']['arguments'], 'payload-mismatch',
            'Arguments must exactly match the compiled prompt, transparency and verified source paths; recent history and unsupported fields cannot be substituted.')
    return {'status': plan['status'], 'payload_validation': 'valid', 'actual_route': plan['actual_route'],
            'request_sha256': plan['request_sha256'], 'execution': 'not-called'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('capabilities')
    plan_cmd = commands.add_parser('plan')
    plan_cmd.add_argument('request', type=Path)
    plan_cmd.add_argument('--payload-only', action='store_true')
    check = commands.add_parser('preflight')
    check.add_argument('request', type=Path)
    check.add_argument('payload', type=Path, help='JSON containing only actual tool arguments')
    args = parser.parse_args()
    if args.command == 'capabilities':
        output, blocked = CAPABILITIES, False
    else:
        plan = build_plan(read_json(args.request), args.request.parent)
        blocked = plan['status'] == 'blocked'
        if args.command == 'preflight':
            output = validate_payload(read_json(args.payload), plan)
        elif args.payload_only:
            require(plan['invocation'] is not None, 'no-callable-plan', 'This request has no invocation; inspect its full plan.')
            output = plan['invocation']['arguments']
        else:
            output = plan
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 2 if blocked else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Invalid, OSError, ValueError, TypeError, KeyError, ImportError) as error:
        print(json.dumps({'status': 'blocked', 'invocation': None, 'diagnostics': [
            {'code': getattr(error, 'code', 'invalid-input'), 'detail': str(error)}]}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
