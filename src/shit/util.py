import logging
import subprocess


def shell_command(args, log_context):
    try:
        is_shell = isinstance(args, str)
        if not is_shell:
            logging.debug(f"Shell command: {' '.join(args)}")
        else:
            logging.debug(f"Shell command: {args}")

        proc = subprocess.Popen(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors='replace',
            shell=is_shell
        )
        for line in proc.stdout:
            logging.info(f"[{log_context}] {line.rstrip('\r\n')}")
        proc.wait()
        if proc.returncode != 0:
            raise subprocess.CalledProcessError(proc.returncode, args)
        return proc.returncode
    except Exception as e:
        if not isinstance(e, subprocess.CalledProcessError):
            logging.error(f"[{log_context}] Command execution failed: {e}")
        raise
