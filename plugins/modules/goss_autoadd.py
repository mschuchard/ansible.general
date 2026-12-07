#!/usr/bin/python

# Copyright (c) Matthew Schuchard
# MIT License (see LICENSE or https://opensource.org/license/mit)
"""ansible module for goss autoadd"""

DOCUMENTATION = r"""
---
module: goss_autoadd

short_description: Module to automatically add all matching resources to a gossfile.

version_added: "1.5.0"

description: Automatically adds every resource of any type that matches each name to a gossfile. The attributes of each resource are populated from the current state of the system. The gossfile is created if it does not already exist.

options:
    gossfile:
        description: The specific gossfile that the resources are added to.
        required: false
        default: goss.yaml
        type: path
    name:
        description: The names to match against resources on the system. A name containing a slash is also matched as a file. For example, 'httpd' may match a package, a service, a process, a user, and a group.
        required: true
        type: list
        elements: str
    package:
        description: The package type to use.
        required: false
        type: str

requirements:
    - goss >= 0.4.0

author: Matthew Schuchard (@mschuchard)
"""

EXAMPLES = r"""
# automatically add all resources matching httpd to the default location gossfile
- name: Automatically add all resources matching httpd to the default location gossfile
  mschuchard.general.goss_autoadd:
    name: httpd

# automatically add all resources matching a file path and a name to a gossfile at /path/to/my_gossfile.yaml
- name: Automatically add all resources matching a file path and a name to a gossfile at /path/to/my_gossfile.yaml
  mschuchard.general.goss_autoadd:
    gossfile: /path/to/my_gossfile.yaml
    name:
    - /etc/httpd/conf/httpd.conf
    - sshd

# automatically add all resources matching nginx using the dpkg package type
- name: Automatically add all resources matching nginx using the dpkg package type
  mschuchard.general.goss_autoadd:
    package: dpkg
    name: nginx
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
    """primary function for goss autoadd module"""
    # instanstiate ansible module
    module = AnsibleModule(
        argument_spec={
            'gossfile': {'type': 'path', 'required': False, 'default': Path.cwd()},
            'name': {'type': 'list', 'elements': 'str', 'required': True},
            'package': {'type': 'str', 'required': False},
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
    command: list[str] = goss.cmd(action='autoadd', args=flags_args[1], gossfile=gossfile)

    # exit early for check mode
    if module.check_mode:
        module.exit_json(changed=False, command=command)

    # goss autoadd rewrites the gossfile on every execution, so record the contents prior to execution for idempotence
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
