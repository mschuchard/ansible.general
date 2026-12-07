"""unit test for goss autoadd module"""

import json

import pytest

from ansible_collections.mschuchard.general.plugins.modules import goss_autoadd
from ansible_collections.mschuchard.general.tests.unit.plugins.modules import utils


def test_goss_autoadd_gossfile_name(capfd, tmp_path):
    """test goss autoadd creates a nonexistent gossfile with matching resources, and is idempotent on repeat"""
    gossfile = tmp_path / 'goss.yaml'
    utils.set_module_args({'gossfile': str(gossfile), 'name': ['/etc']})
    with pytest.raises(SystemExit, match='0'):
        goss_autoadd.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert info['changed']
    assert 'autoadd' in info['command']
    assert '-g' in info['command']
    assert str(gossfile) in info['command']
    assert '/etc' == info['command'][-1]
    assert gossfile.is_file()
    assert '/etc:' in gossfile.read_text(encoding='UTF-8')

    # repeating the same addition does not alter the gossfile
    utils.set_module_args({'gossfile': str(gossfile), 'name': ['/etc']})
    with pytest.raises(SystemExit, match='0'):
        goss_autoadd.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']


def test_goss_autoadd_multiple_names_package(capfd):
    """test goss autoadd with multiple names and package in ansible check mode"""
    utils.set_module_args({'package': 'dpkg', 'name': ['/etc/passwd', 'sshd'], '_ansible_check_mode': True})
    with pytest.raises(SystemExit, match='0'):
        goss_autoadd.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']
    assert info['command'][:4] == ['goss', '--package', 'dpkg', 'autoadd']
    assert info['command'][-2:] == ['/etc/passwd', 'sshd']
    # ansible check mode exits before goss executes
    assert 'stdout' not in info


def test_goss_autoadd_check_mode_nonexistent_gossfile(capfd, tmp_path):
    """test goss autoadd in ansible check mode does not create a nonexistent gossfile"""
    gossfile = tmp_path / 'goss.yaml'
    utils.set_module_args({'gossfile': str(gossfile), 'name': ['/etc'], '_ansible_check_mode': True})
    with pytest.raises(SystemExit, match='0'):
        goss_autoadd.main()

    stdout, stderr = capfd.readouterr()
    assert not stderr

    info = json.loads(stdout)
    assert not info['changed']
    assert not gossfile.exists()


def test_goss_autoadd_name_required(capfd):
    """test goss autoadd fails without a name"""
    utils.set_module_args({})
    with pytest.raises(SystemExit, match='1'):
        goss_autoadd.main()

    stdout, _ = capfd.readouterr()

    info = json.loads(stdout)
    assert info['failed']
    assert 'missing required arguments: name' in info['msg']
