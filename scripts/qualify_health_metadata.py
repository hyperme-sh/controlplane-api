"""Prove one reviewed metadata-only transition without weakening byte contracts."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from export_release_contract import snapshot
from verify_release_candidate import verify

ROOT = Path(__file__).resolve().parents[1]
_IDENTITY_REQUIREMENT = b'Requires-Dist: controlplane-identity @ git+https://github.com/hyperme-sh/controlplane-identity.git@'
_APPROVED_VERSION = '0.23.1'


def prove(before, after, definition, installer):
    if before.keys() != after.keys() or any(before[k] != after[k] for k in before if k != 'packaged_file_sha256'):
        raise ValueError('Contract shape or coverage changed')
    old, new = before['packaged_file_sha256'], after['packaged_file_sha256']
    if old.keys() != new.keys():
        raise ValueError('Runtime inventory changed')
    changed = {name for name in old if old[name] != new[name]}
    path = definition['runtime_path']
    if changed != {path} or old[path] != definition['before_sha256'] or new[path] != definition['after_sha256']:
        raise ValueError('Not the exact reviewed health metadata transition')
    if installer != definition['dist_info_sha256']:
        raise ValueError('Installer metadata or resources changed')


def qualify(wheel, output):
    definition = json.loads((ROOT / 'compatibility/health-field-metadata.json').read_text())
    baseline_manifest = json.loads((ROOT / 'releases/candidate/release.json').read_text())
    baseline = (ROOT / 'releases/candidate/contract.json').read_bytes()
    recorded = baseline_manifest['components']['controlplane-api']
    if (baseline_manifest.get('schema_version') != 1
            or set(baseline_manifest.get('components', {})) != {'controlplane-api'}
            or baseline_manifest.get('line') != definition['version'].rsplit('.', 1)[0]
            or recorded['artifact']['kind'] != 'package'
            or recorded['artifact']['uri'] != 'urn:sha256:' + definition['baseline_wheel_sha256']
            or hashlib.sha256(baseline).hexdigest() != definition['baseline_contract_sha256']
            or recorded['contract_sha256'] != definition['baseline_contract_sha256']
            or recorded['artifact']['sha256'] != definition['baseline_wheel_sha256']
            or recorded['version'] != definition['version']):
        raise ValueError('Historical qualification differs from verified baseline')
    contract, evidence = snapshot(wheel)
    if evidence['version'] != _APPROVED_VERSION:
        raise ValueError('Expected the approved API v0.23.1 package version')
    with zipfile.ZipFile(wheel) as archive:
        prefix = f'controlplane_api-{_APPROVED_VERSION}.dist-info/'
        installer = {name.removeprefix(prefix): hashlib.sha256(archive.read(name)).hexdigest()
                     for name in archive.namelist() if name.startswith(prefix) and name != prefix + 'RECORD'}
    with zipfile.ZipFile(wheel) as archive:
        notice = archive.read(prefix + 'licenses/NOTICE')
        if notice != (ROOT / 'NOTICE').read_bytes():
            raise ValueError('Owner notice differs')
        metadata = archive.read(prefix + 'METADATA')
        marker = b'License-File: NOTICE\n'
        if metadata.count(marker) != 1:
            raise ValueError('Expected exactly one owner NOTICE metadata field')
        identity_pin = _IDENTITY_REQUIREMENT + b'v0.16.0\n'
        if metadata.count(identity_pin) != 1:
            raise ValueError('Expected the reviewed Identity v0.16.0 dependency')
        version_field = f'\nVersion: {_APPROVED_VERSION}\n'.encode()
        if metadata.count(version_field) != 1:
            raise ValueError('Expected the approved version field in API wheel metadata')
        previous_metadata = metadata.replace(marker, b'', 1).replace(
            identity_pin, _IDENTITY_REQUIREMENT + b'v0.15.0\n', 1
        ).replace(
            version_field, f"\nVersion: {definition['version']}\n".encode(), 1
        )
        installer['METADATA'] = hashlib.sha256(previous_metadata).hexdigest()
        del installer['licenses/NOTICE']
    before = json.loads(baseline)
    after = json.loads(contract)
    policy_path = ROOT / 'compatibility/password-policy.json'
    policy = json.loads(policy_path.read_text())
    runtime_path = 'controlplane_api/utils.py'
    audit = json.loads((ROOT / 'compatibility/audit-storage.json').read_text())
    if (audit.get('schema_version') != 1
            or audit['before_utils_sha256'] != policy['after_sha256']
            or before['packaged_file_sha256'][runtime_path] != policy['before_sha256']
            or set(audit['after_sha256']) != {runtime_path, 'controlplane_api/audit_files.py'}
            or any(after['packaged_file_sha256'].get(name) != digest
                   for name, digest in audit['after_sha256'].items())):
        raise ValueError('Audit storage transition differs from the declared candidate')
    # Check the historical health and password changes independently of this fix.
    health_only = json.loads(contract)
    health_only['packaged_file_sha256'][runtime_path] = policy['before_sha256']
    del health_only['packaged_file_sha256']['controlplane_api/audit_files.py']
    rotation = json.loads((ROOT / 'compatibility/edge-secret-settings.json').read_text())
    rotation_path = 'controlplane_api/config/__init__.py'
    if (rotation.get('schema_version') != 1 or rotation.get('runtime_path') != rotation_path
            or before['packaged_file_sha256'].get(rotation_path) != rotation['before_sha256']
            or after['packaged_file_sha256'].get(rotation_path) != rotation['after_broker_removal_sha256']):
        raise ValueError('Edge secret and broker settings differ from the declared transitions')
    health_only['packaged_file_sha256'][rotation_path] = rotation['before_sha256']
    if (installer.get('METADATA') != rotation['metadata_after_sha256']
            or definition['dist_info_sha256']['METADATA'] != rotation['metadata_before_sha256']):
        raise ValueError('Identity dependency metadata differs from the declared transition')
    installer['METADATA'] = rotation['metadata_before_sha256']
    prove(before, health_only, definition, installer)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'contract.json').write_bytes(contract)
    (output / 'evidence.json').write_text(json.dumps(evidence, indent=2) + '\n')
    manifest = {'schema_version': 1, 'line': _APPROVED_VERSION.rsplit('.', 1)[0], 'components': {
        'controlplane-api': {'version': _APPROVED_VERSION, 'contract': 'contract.json',
                            'contract_sha256': evidence['contract_sha256'],
                            'artifact': {'kind': 'package', 'sha256': evidence['wheel_sha256'],
                                         'uri': 'urn:sha256:' + evidence['wheel_sha256']}}}}
    (output / 'release.json').write_text(json.dumps(manifest, indent=2) + '\n')
    verify(output / 'release.json', output / 'contract.json', output / 'evidence.json', 'controlplane-api')
    receipt = {'schema_version': 1, 'kind': 'development-audit-storage-change',
               'password_policy_definition_sha256': hashlib.sha256(policy_path.read_bytes()).hexdigest(), 'stable_release': False,
               'baseline_wheel_sha256': definition['baseline_wheel_sha256'],
               'baseline_contract_sha256': definition['baseline_contract_sha256'],
               'candidate_wheel_sha256': evidence['wheel_sha256'],
               'candidate_contract_sha256': evidence['contract_sha256'],
               'definition_sha256': hashlib.sha256((ROOT / 'compatibility/health-field-metadata.json').read_bytes()).hexdigest()}
    (output / 'compatibility.json').write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wheel', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    qualify(args.wheel, args.output)
    print('Health metadata and password policy transitions verified; source qualification only')
