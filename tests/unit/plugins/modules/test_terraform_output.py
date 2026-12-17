"""unit test for terraform output module"""

import json

import pytest

from ansible_collections.mschuchard.general.plugins.modules import terraform_output
from ansible_collections.mschuchard.general.tests.unit.plugins.modules import utils


def test_terraform_output_defaults(capfd):
    """test terraform output with defaults in ansible check mode"""
    utils.set_module_args({'_ansible_check_mode': True})
    with pytest.raises(SystemExit, match='0'):
        terraform_output.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']
    # the root module has no outputs specified, so nothing beyond the base command should be emitted
    assert ['terraform', 'output', '-no-color'] == info['command']
    # ansible check mode exits before terraform executes
    assert 'stdout' not in info


def test_terraform_output_config(capfd):
    """test terraform output with config and without any state"""
    utils.set_module_args({'config_dir': str(utils.fixtures_dir()), 'json': True})
    with pytest.raises(SystemExit, match='0'):
        terraform_output.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']
    assert f'-chdir={utils.fixtures_dir()}' in info['command']
    assert '-json' in info['command']


def test_terraform_output_name_raw(capfd):
    """test terraform output with name and raw in ansible check mode"""
    utils.set_module_args({'name': 'instance_ip', 'raw': True, '_ansible_check_mode': True})
    with pytest.raises(SystemExit, match='0'):
        terraform_output.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']
    assert '-raw' in info['command']
    # the output name is a positional argument, and so must be the final element of the command after the flags
    assert 'instance_ip' == info['command'][-1]
    assert info['command'].index('-raw') < info['command'].index('instance_ip')


def test_terraform_output_json_state(capfd):
    """test terraform output with json, name, and legacy local backend state path in ansible check mode"""
    utils.set_module_args({'json': True, 'name': 'vpc_id', 'state': f'{utils.fixtures_dir()}/in.tfstate', '_ansible_check_mode': True})
    with pytest.raises(SystemExit, match='0'):
        terraform_output.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']
    assert '-json' in info['command']
    assert f'-state={utils.fixtures_dir()}/in.tfstate' in info['command']
    assert 'vpc_id' == info['command'][-1]
    assert info['command'].index(f'-state={utils.fixtures_dir()}/in.tfstate') < info['command'].index('vpc_id')


def test_terraform_output_nonexistent_name(capfd):
    """test terraform output exits 0 with warning on an output name that does not exist in the state"""
    utils.set_module_args({'config_dir': str(utils.fixtures_dir()), 'name': 'nonexistent_output'})
    with pytest.raises(SystemExit, match='0'):
        terraform_output.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']
    assert 'Warning: No outputs found' in info['stdout']
    assert 'nonexistent_output' == info['command'][-1]


def test_terraform_output_json_raw_exclusive(capfd):
    """test terraform output fails when json and raw are both specified"""
    utils.set_module_args({'json': True, 'raw': True, 'name': 'instance_ip'})
    with pytest.raises(SystemExit, match='1'):
        terraform_output.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert info['failed']
    assert 'parameters are mutually exclusive: json|raw' in info['msg']


def test_terraform_output_raw_requires_name(capfd):
    """test terraform output fails when raw is specified without a name"""
    utils.set_module_args({'raw': True})
    with pytest.raises(SystemExit, match='1'):
        terraform_output.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert info['failed']
    assert "missing parameter(s) required by 'raw': name" in info['msg']
