"""unit test for goss add module"""

import json

import pytest

from ansible_collections.mschuchard.general.plugins.modules import goss_add
from ansible_collections.mschuchard.general.tests.unit.plugins.modules import utils


def test_goss_add_gossfile_resource_name(capfd, tmp_path):
    """test goss add creates a nonexistent gossfile with a resource, and is idempotent on repeat"""
    gossfile = tmp_path / 'goss.yaml'
    utils.set_module_args({'gossfile': str(gossfile), 'resource': 'file', 'name': ['/etc']})
    with pytest.raises(SystemExit, match='0'):
        goss_add.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert info['changed']
    assert info['command'][-2:] == ['file', '/etc']
    assert '-g' in info['command']
    assert str(gossfile) in info['command']
    assert 'add' in info['command']
    assert gossfile.is_file()
    assert '/etc:' in gossfile.read_text(encoding='UTF-8')

    # repeating the same addition does not alter the gossfile
    utils.set_module_args({'gossfile': str(gossfile), 'resource': 'file', 'name': ['/etc']})
    with pytest.raises(SystemExit, match='0'):
        goss_add.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']


def test_goss_add_exclude_attr_multiple_names(capfd, tmp_path):
    """test goss add with multiple names and excluded attributes"""
    gossfile = tmp_path / 'goss.yaml'
    utils.set_module_args({'gossfile': str(gossfile), 'resource': 'file', 'name': ['/etc', '/tmp'], 'exclude_attr': ['size', 'mode']})
    with pytest.raises(SystemExit, match='0'):
        goss_add.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert info['changed']
    assert info['command'].count('--exclude-attr') == 2
    assert 'size' in info['command']
    assert 'mode' in info['command']
    # the positional resource type and names are the final elements of the command
    assert info['command'][-3:] == ['file', '/etc', '/tmp']
    content = gossfile.read_text(encoding='UTF-8')
    assert '/etc:' in content
    assert '/tmp:' in content
    assert 'size:' not in content
    assert 'mode:' not in content


def test_goss_add_log_level_package(capfd):
    """test goss add with log level and package in ansible check mode"""
    utils.set_module_args({'log_level': 'debug', 'package': 'rpm', 'resource': 'package', 'name': ['httpd'], '_ansible_check_mode': True})
    with pytest.raises(SystemExit, match='0'):
        goss_add.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']
    # global args precede the action, and the positional resource type and name are final
    assert info['command'][:5] == ['goss', '-L', 'DEBUG', '--package', 'rpm']
    assert info['command'][5] == 'add'
    assert info['command'][-2:] == ['package', 'httpd']
    # ansible check mode exits before goss executes
    assert 'stdout' not in info


def test_goss_add_check_mode_nonexistent_gossfile(capfd, tmp_path):
    """test goss add in ansible check mode does not create a nonexistent gossfile"""
    gossfile = tmp_path / 'goss.yaml'
    utils.set_module_args({'gossfile': str(gossfile), 'resource': 'kernel-param', 'name': ['kernel.ostype'], '_ansible_check_mode': True})
    with pytest.raises(SystemExit, match='0'):
        goss_add.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']
    assert info['command'][-2:] == ['kernel-param', 'kernel.ostype']
    assert not gossfile.exists()


def test_goss_add_invalid_resource(capfd):
    """test goss add fails on an unsupported resource type"""
    utils.set_module_args({'resource': 'registry', 'name': ['HKLM']})
    with pytest.raises(SystemExit, match='1'):
        goss_add.main()

    stdout, _ = capfd.readouterr()

    info = json.loads(stdout)
    assert info['failed']
    assert 'value of resource must be one of' in info['msg']


def test_goss_add_invalid_gossfile(capfd, tmp_path):
    """test goss add fails on an existing gossfile with invalid content"""
    gossfile = tmp_path / 'goss.yaml'
    gossfile.write_text('foo: [bar', encoding='UTF-8')
    utils.set_module_args({'gossfile': str(gossfile), 'resource': 'file', 'name': ['/etc'], '_ansible_check_mode': True})
    with pytest.warns(SyntaxWarning), pytest.raises(ValueError):
        goss_add.main()
