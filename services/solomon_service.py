"""Small service dispatcher; does not import any previous Moss applications."""
import sys
import solomon
import wifi
import bluetooth
if __name__=="__main__":
    try:
        args=sys.argv[2:]
        if args==["--stdin"]:
            args=[v.decode("utf-8") for v in sys.stdin.buffer.read(16000).split(b"\0")[:-1]]
        print({"solomon":solomon.call,"wifi":wifi.call,"bluetooth":bluetooth.call}[sys.argv[1]](*args))
    except Exception as exc:
        print("Error: "+str(exc),file=sys.stderr);sys.exit(1)
