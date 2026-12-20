# simple home infra tool

## Example commands

```
# Show status of all configured deployments
$ shit stacks

# Override config repo (default from environment)
$ shit stacks -t ~/repos/shit

# Update a particular named stack
$ shit update vaermina

# Get the stack's status
$ shit status vaermina

# Deploy a local checkout - stack is autodetected if the dir defined as a source for some package
$ shit update ~/repos/vaermina-stack

# Deploy a checkout from cwd
$ shit update
```
