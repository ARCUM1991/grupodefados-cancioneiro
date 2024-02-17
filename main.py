import yaml


def define_env(env):
    """
    This is the hook for the macros plugin.
    """

    # Load the YAML file
    with open("docs/_data.yaml", "r") as file:
        data = yaml.safe_load(file)

    # Make the data available as variables in the MkDocs environment
    env.variables.update(data)
