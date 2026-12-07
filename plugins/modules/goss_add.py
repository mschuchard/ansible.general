#!/usr/bin/python

# Copyright (c) Matthew Schuchard
# MIT License (see LICENSE or https://opensource.org/license/mit)
"""ansible module for goss add"""

DOCUMENTATION = r"""
---
module: goss_add

short_description: Module to add resources to a gossfile.

version_added: "1.5.0"

description: Adds one or more resources of a single resource type to a gossfile. The attributes of each resource are populated from the current state of the system. The gossfile is created if it does not already exist.

options:
    exclude_attr:
        description: Exclude the following attributes when adding a new resource.
        required: false
        type: list
        elements: str
    gossfile:
        description: The specific gossfile that the resources are added to.
        required: false
        default: goss.yaml
        type: path
    log_level:
        description: GoSS log verbosity level.
        required: false
        default: INFO
        type: str
    name:
        description: The names of the resources to add. The format of each name depends on the resource type; for example, an addr is 'google.com:80' and a port is '80' or 'udp:123'.
        required: true
        type: list
        elements: str
    package:
        description: The package type to use.
        required: false
        type: str
    resource:
        description: The type of the resource to add.
        required: true
        type: str
        choices: ['package', 'file', 'addr', 'port', 'service', 'user', 'group', 'command', 'dns', 'process', 'http', 'goss', 'kernel-param', 'mount', 'interface']

requirements:
    - goss >= 0.4.0

author: Matthew Schuchard (@mschuchard)
"""

EXAMPLES = r"""
# add a package resource to the default location gossfile
- name: Add a package resource to the default location gossfile
  mschuchard.general.goss_add:
    resource: package
    name: httpd

# add two file resources to a gossfile at /path/to/my_gossfile.yaml
- name: Add two file resources to a gossfile at /path/to/my_gossfile.yaml
  mschuchard.general.goss_add:
    gossfile: /path/to/my_gossfile.yaml
    resource: file
    name:
    - /etc/passwd
    - /etc/group

# add a file resource to the default location gossfile without the size and mode attributes
- name: Add a file resource to the default location gossfile without the size and mode attributes
  mschuchard.general.goss_add:
    resource: file
    name: /etc
    exclude_attr:
    - size
    - mode

# add a port resource using the rpm package type
- name: Add a port resource using the rpm package type
  mschuchard.general.goss_add:
    package: rpm
    resource: port
    name: udp:123
"""

RETURN = r"""
command:
    description: The raw GoSS command executed by Ansible.
    type: str
    returned: always
"""

from pathlib import Path

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.mschuchard.general.plugins.module_utils import goss, universal


def main() -> None:
    """primary function for goss add module"""
    # instanstiate ansible module
    module = AnsibleModule(
        argument_spec={
            'exclude_attr': {'type': 'list', 'elements': 'str', 'required': False},
            'gossfile': {'type': 'path', 'required': False, 'default': Path.cwd()},
            'log_level': {'type': 'str', 'required': False},
            'name': {'type': 'list', 'elements': 'str', 'required': True},
            'package': {'type': 'str', 'required': False},
            'resource': {
                'type': 'str',
                'required': True,
                'choices': [
                    'package',
                    'file',
                    'addr',
                    'port',
                    'service',
                    'user',
                    'group',
                    'command',
                    'dns',
                    'process',
                    'http',
                    'goss',
                    'kernel-param',
                    'mount',
                    'interface',
                ],
            },
        },
        supports_check_mode=True,
    )

    # initialize
    changed: bool = False
    gossfile: Path = Path(module.params.pop('gossfile'))
    cwd: Path = Path.cwd() if gossfile == Path.cwd() else gossfile.parent

    # check optional params
    flags_args: tuple[set[str], dict] = universal.params_to_flags_args(module.params, module.argument_spec)

    # determine goss command
    command: list[str] = goss.cmd(action='add', args=flags_args[1], gossfile=gossfile)

    # exit early for check mode
    if module.check_mode:
        module.exit_json(changed=False, command=command)

    # goss add rewrites the gossfile on every execution, so record the contents prior to execution for idempotence
    content_before: str | None = goss.gossfile_contents(gossfile)

    # execute goss
    return_code: int
    stdout: str
    stderr: str
    return_code, stdout, stderr = module.run_command(command, cwd=cwd)

    # check idempotence
    if goss.gossfile_contents(gossfile) != content_before:
        changed = True

    # post-process
    if return_code == 0:
        module.exit_json(changed=changed, stdout=stdout, stderr=stderr, command=command)
    else:
        module.fail_json(
            msg=stderr.rstrip(),
            return_code=return_code,
            cmd=command,
            stdout=stdout,
            stdout_lines=stdout.splitlines(),
            stderr=stderr,
            stderr_lines=stderr.splitlines(),
        )


if __name__ == '__main__':
    main()
