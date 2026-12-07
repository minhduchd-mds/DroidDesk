"""Disjoint client/server version; upstream's version check rejects mixed pairs."""
from common import replace
VERSION="5.0.1-ddlab.2"
def apply(root):
    replace(root,"meson.build","version: '5.0.1'","version: '"+VERSION+"'")
    replace(root,"server/build.gradle",'versionName "5.0.1"','versionName "'+VERSION+'"')
