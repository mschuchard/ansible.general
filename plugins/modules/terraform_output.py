#!/usr/bin/python

# Copyright (c) Matthew Schuchard
# MIT License (see LICENSE or https://opensource.org/license/mit)
"""ansible module for terraform output"""

DOCUMENTATION = r"""
---
module: terraform_output

short_description: Module to read Terraform root module output variables from the state.

version_added: "1.5.0"

description: Reads an output variable from a Terraform state file and returns the value. With no name specified, all the outputs for the root module are returned. This module never modifies the state or the infrastructure.

options:
    config_dir:
        description: Location of the directory containing the Terraform root module config files.
        required: false
        default: cwd
        type: path
    json:
        description: Machine readable output will be returned in JSON format. This is mutually exclusive with the raw parameter.
        required: false
        default: false
        type: bool
    name:
        description: The name of a single output variable to read. If not specified, then all outputs are returned.
        required: false
        type: str
    raw:
        description: For value types that can be automatically converted to a string, returns the raw string directly instead of a human-oriented representation of the value. This requires the name parameter, and is mutually exclusive with the json parameter.
        required: false
        default: false
        type: bool
    state:
        description: Path to the state file to read. Defaults to "terraform.tfstate". This is a legacy option for the local backend only.
        required: false
        type: path

requirements:
    - terraform >= 1.0

author: Matthew Schuchard (@mschuchard)
"""

EXAMPLES = r"""
# read all outputs for the root module in /path/to/terraform_config_dir
- name: Read all outputs for the root module in /path/to/terraform_config_dir
  mschuchard.general.terraform_output:
    config_dir: /path/to/terraform_config_dir

# read all outputs for the root module in the current directory in JSON format
- name: Read all outputs for the root module in the current directory in JSON format
  mschuchard.general.terraform_output:
    json: true
  register: terraform_outputs

# read the raw string value of the instance_ip output
- name: Read the raw string value of the instance_ip output
  mschuchard.general.terraform_output:
    name: instance_ip
    raw: true

# read the vpc_id output from a legacy local backend state file
- name: Read the vpc_id output from a legacy local backend state file
  mschuchard.general.terraform_output:
    name: vpc_id
    state: /path/to/in.tfstate
"""

RETURN = r"""
command:
    description: The raw Terraform command executed by Ansible.
    type: str
    returned: always
    sample: 'terraform output -json instance_ip'
"""

from pathlib import Path

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.mschuchard.general.plugins.module_utils import terraform, universal


def main() -> None:
    """primary function for terraform output module"""
    # instanstiate ansible module
    module = AnsibleModule(
        argument_spec={
            'config_dir': {'type': 'path', 'required': False, 'default': Path.cwd()},
            'json': {'type': 'bool', 'required': False},
            'name': {'type': 'str', 'required': False},
            'raw': {'type': 'bool', 'required': False},
            'state': {'type': 'path', 'required': False},
        },
        mutually_exclusive=[('json', 'raw')],
        required_by={'raw': 'name'},
        supports_check_mode=True,
    )

    # initialize
    config_dir: Path = Path(module.params.pop('config_dir'))
    # name is a positional argument to terraform output, so pop it to append after all flags and args
    output_name: str | None = module.params.pop('name')

    # check optional params
    flags_args: tuple[set[str], dict] = universal.params_to_flags_args(module.params, module.argument_spec)

    # convert ansible params to terraform args
    terraform.ansible_to_terraform(flags_args[1])

    # determine terraform command
    command: list[str] = terraform.cmd(action='output', flags=flags_args[0], args=flags_args[1], target_dir=config_dir)

    # the output name is a positional argument to terraform output, so it must follow all flags and args
    if output_name:
        command.append(output_name)

    # exit early for check mode
    if module.check_mode:
        module.exit_json(changed=False, command=command)

    # execute terraform
    return_code: int
    stdout: str
    stderr: str
    return_code, stdout, stderr = module.run_command(command, cwd=config_dir, environ_update={'TF_IN_AUTOMATION': 'true'})

    # post-process
    # reading outputs never modifies the state or the infrastructure
    if return_code == 0:
        module.exit_json(changed=False, stdout=stdout, stderr=stderr, command=command)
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
