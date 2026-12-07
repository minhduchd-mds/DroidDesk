"""Apply lab changes only to a clean pinned scrcpy checkout."""
import argparse
from pathlib import Path
from common import verify
import protocol,encoder,quality,client,upstream_tests
def main():
    p=argparse.ArgumentParser()
    p.add_argument("upstream",type=Path)
    a=p.parse_args()
    verify(a.upstream)
    for module in (protocol,encoder,quality,client,upstream_tests):
        module.apply(a.upstream)
    print("Applied experimental matched client/server changes. Do not mix with stock binaries.")
if __name__=="__main__":main()
