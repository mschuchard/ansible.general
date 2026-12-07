"""goss module utilities"""

import json
import warnings
from pathlib import Path
from typing import Final

from ansible_collections.mschuchard.general.plugins.module_utils import universal


# dictionary that maps input args to goss flags
FLAGS_MAP: Final[dict[str, dict[str, str]]] = {
    'render': {'debug': '--debug'},
}

# list of resource types that can be added to a gossfile
ADD_RESOURCES: Final[list[str]] = [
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
]

# dictionary that maps input args to goss args
GLOBAL_ARGS_MAP: Final[dict[str, str]] = {'log_level': '-L', 'package': '--package', 'vars': '--vars', 'vars_inline': '--vars-inline'}
ARGS_MAP: Final[dict[str, dict[str, str]]] = {
    # resource and name are positional for add, and name is positional for autoadd, and so have no flag
    'add': {
        'exclude_attr': '--exclude-attr',
        'name': '',
        'resource': '',
    },
    'autoadd': {
        'name': '',
    },
    'serve': {
        'cache': '-c',
        'endpoint': '-e',
        'format': '-f',
        'format_opts': '-o',
        'max_concur': '--max-concurrent',
        'port': '-l',
    },
    'validate': {
        'format': '-f',
        'format_opts': '-o',
        'max_concur': '--max-concurrent',
        'retry_timeout': '-r',
        'sleep': '-s',
    },
}


def cmd(action: str, flags: set[str] = set(), args: dict[str, str | int | dict | list[str]] = {}, gossfile: Path | None = None) -> list[str]:
    """constructs a list representing the goss command to execute"""
    # default gossfile value
    if gossfile is None:
        gossfile: Path = Path.cwd()

    # verify command
    if action not in FLAGS_MAP | ARGS_MAP:
        raise RuntimeError(f'Unsupported GoSS action attempted: {action}')

    # initialize goss command with executable, global args, and action
    # IMPORTANT: global_args_to_cmd mutates the args reference by removing global argument entries
    # the add and autoadd actions create the gossfile if it does not yet exist, so only the other actions require an existing gossfile
    command: list[str] = ['goss'] + global_args_to_cmd(gossfile=gossfile, args=args, must_exist=action not in ['add', 'autoadd']) + [action]

    # disable color if validate action
    if action == 'validate':
        command.append('--no-color')

    # append list of flag commands
    universal.action_flags_command(command, flags, FLAGS_MAP.get(action, {}))

    # construct list of goss args
    # not all actions have args, so return empty dict by default to shortcut to RuntimeError for unsupported arg if arg specified for action without args
    action_args_map: dict[str, str] = ARGS_MAP.get(action, {})
    positional_args: dict[str, str | int | dict | list[str]] = {}
    for arg, arg_value in args.items():
        # verify this is a valid action argument
        if arg in action_args_map:
            # resource and name args are positional for add and autoadd; defer until after all other args
            if action in ['add', 'autoadd'] and arg in ['resource', 'name']:
                positional_args[arg] = arg_value
                continue
            # list args require the arg flag to be repeated before each value
            if isinstance(arg_value, list):
                for value in arg_value:
                    command.extend([action_args_map[arg], str(value)])
                continue

            # port arg requires int-->str and : prefix
            if arg == 'port':
                arg_value = f':{arg_value}'
            elif arg == 'format' and arg_value not in [
                'documentation',
                'json',
                'junit',
                'nagios',
                'prometheus',
                'rspecish',
                'silent',
                'structured',
                'tap',
            ]:
                raise ValueError('The "format" parameter value must be a valid accepted format for GoSS')
            elif arg == 'format_opts' and arg_value not in ['perfdata', 'pretty', 'verbose']:
                raise ValueError('The "format_opts" parameter value must be one of: perfdata, pretty, or verbose.')

            # append the value interpolated with the arg name from the dict to the command
            command.extend([action_args_map[arg], str(arg_value)])
        else:
            # unsupported arg specified
            warnings.warn(f'Unsupported GoSS arg specified: {arg}', RuntimeWarning)

    # append positional args last so the resource type (add only) and then the resource names are always the final elements of the command
    if action in ['add', 'autoadd']:
        resource: str | int | dict | list[str] | None = positional_args.get('resource')
        names: str | int | dict | list[str] | None = positional_args.get('name')

        # the resource type is also required by goss for the add action, and both are typically caught before this point
        if action == 'add' and (not resource or not names):
            raise RuntimeError('Both resource and name must be provided for add action')
        # the resource names are required by goss for the autoadd action (typically caught before this point)
        if not names:
            raise RuntimeError(f'Name must be provided for {action} action')

        if action == 'add':
            # validate resource type
            if resource not in ADD_RESOURCES:
                raise ValueError(f'The specified parameter value for resource {resource} is not acceptable for GoSS')

            command.append(str(resource))

        command.extend(names if isinstance(names, list) else [str(names)])

    return command


def gossfile_contents(gossfile: Path) -> str | None:
    """returns the contents of the gossfile, or None if the gossfile does not exist
    the default (cwd) gossfile is implicitly goss.yaml within the cwd
    this is used to detect changes by actions that rewrite the gossfile on every execution"""
    # the default gossfile is implicitly goss.yaml within the cwd
    gossfile_path: Path = Path.cwd() / 'goss.yaml' if gossfile == Path.cwd() else gossfile

    return gossfile_path.read_text(encoding='UTF-8') if gossfile_path.is_file() else None


def global_args_to_cmd(gossfile: Path, args: dict = {}, must_exist: bool = True) -> list[str]:
    """converts goss global arguments into a list of strings suitable for extending to a command"""
    # initialize command to return
    command: list[str] = []

    # check if log_level is specified
    if 'log_level' in args:
        command.extend([GLOBAL_ARGS_MAP['log_level'], str(args['log_level']).upper()])
        # remove log_level from args to avoid doublecheck with action args
        del args['log_level']

    # check if vars is specified
    if 'vars' in args:
        vars_file: Path = args['vars']
        # verify vars file exists
        if Path(vars_file).is_file() and universal.validate_json_yaml_file(Path(vars_file)):
            command.extend([GLOBAL_ARGS_MAP['vars'], str(vars_file)])
            # remove vars from args to avoid doublecheck with action args
            del args['vars']
        else:
            raise FileNotFoundError(f'Vars file does not exist or is invalid: {args["vars"]}')
    # check if vars_inline is specified (exclusive with vars)
    elif 'vars_inline' in args:
        # validate the conversion of the vars inline param value to a json string and extend command
        vars_inline_values: dict = args['vars_inline']
        try:
            command.extend([GLOBAL_ARGS_MAP['vars_inline'], json.dumps(vars_inline_values)])
        except TypeError as exc:
            warnings.warn(f'The vars_inline parameter values {vars_inline_values} could not be encoded to a JSON format string', SyntaxWarning)
            raise TypeError(exc) from exc
        # remove vars_inline from args to avoid doublecheck with action args
        del args['vars_inline']

    # check if package is specified
    if 'package' in args:
        # validate package argument
        package_type: str = args['package']
        if package_type not in ['apk', 'dpkg', 'pacman', 'rpm']:
            raise ValueError(f'The specified parameter value for package {package_type} is not acceptable for GoSS')
        # extend command
        command.extend([GLOBAL_ARGS_MAP['package'], package_type])
        # remove package from args to avoid doublecheck with action args
        del args['package']

    # check if gossfile is default so we use implicit cwd within goss cli instead of module logic
    if gossfile != Path.cwd():
        # verify gossfile is a file, and a valid json or yaml file
        if Path(gossfile).is_file() and universal.validate_json_yaml_file(Path(gossfile)):
            # the gossfile argument is universal and must be immediately specified before action
            command.extend(['-g', str(gossfile)])
        # a nonexistent gossfile is acceptable when the action creates it
        elif not must_exist and not Path(gossfile).exists():
            command.extend(['-g', str(gossfile)])
        else:
            # error if gossfile does not exist
            raise FileNotFoundError(f'GoSSfile does not exist or is invalid: {gossfile}')

    return command
