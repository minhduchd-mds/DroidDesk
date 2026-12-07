"""Apply lab changes only to a clean pinned scrcpy checkout."""
import argparse
from pathlib import Path
from common import verify
import version,protocol,encoder,quality,client,ack,debounce,guard,cleanup,upstream_tests
def main():
    p=argparse.ArgumentParser()
    p.add_argument("upstream",type=Path)
    a=p.parse_args()
    verify(a.upstream)
    for module in (version,protocol,encoder,quality,client,ack,debounce,guard,cleanup,upstream_tests):
        module.apply(a.upstream)
    print("Applied experimental matched client/server changes. Do not mix with stock binaries.")
if __name__=="__main__":main()
