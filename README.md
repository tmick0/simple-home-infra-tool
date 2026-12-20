# simple home infra tool

## Example commands

```
# Show status of all configured deployments
$ shit stacks

# Override config repo (default from environment)
$ shit stacks -t ~/repos/shit

# Update a particular named stack
$ shit update vaermina

# Deploy a local checkout - stack is autodetected if cwd defined as a source for some package
$ shit update
```
