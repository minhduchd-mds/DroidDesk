"""v0.12: capability-only MediaCodec probe over existing restricted ADB provider."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def change(path,old,new):
    p=root/path
    s=p.read_text(encoding="utf-8")
    assert s.count(old)==1, (path,old)
    p.write_text(s.replace(old,new,1),encoding="utf-8")
change("app/build.gradle.kts",'versionCode = 11\n        versionName = "0.11.0"','versionCode = 12\n        versionName = "0.12.0"')
src="app/src/main/java/com/droiddesk/workspace/"
(root/(src+"EncoderProbe.kt")).write_text("package com.droiddesk.workspace\n\nimport android.media.MediaCodecInfo\nimport android.media.MediaCodecList\nimport android.os.Build\nimport org.json.JSONArray\nimport org.json.JSONObject\n\nobject EncoderProbe {\n    fun report(): JSONObject {\n        val rows=JSONArray()\n        val sizes=listOf(1280 to 720,1920 to 1080,2560 to 1440,3840 to 2160,720 to 1280,1080 to 1920,1440 to 2560,2160 to 3840)\n        for (codec in MediaCodecList(MediaCodecList.REGULAR_CODECS).codecInfos) {\n            if (!codec.isEncoder || (Build.VERSION.SDK_INT>=29 && codec.isAlias)) continue\n            for (mime in listOf(\"video/avc\",\"video/hevc\")) {\n                if (!codec.supportedTypes.any{it.equals(mime,true)}) continue\n                runCatching {\n                    val cap=codec.getCapabilitiesForType(mime)\n                    if (!cap.colorFormats.contains(MediaCodecInfo.CodecCapabilities.COLOR_FormatSurface)) return@runCatching\n                    val v=cap.videoCapabilities\n                    val modes=JSONArray()\n                    for ((w,h) in sizes) for (fps in listOf(30,60)) {\n                        if (runCatching{v.areSizeAndRateSupported(w,h,fps.toDouble())}.getOrDefault(false))\n                            modes.put(\"$w x $h @ $fps\".replace(\" \",\"\"))\n                    }\n                    rows.put(JSONObject().put(\"name\",codec.name).put(\"mime\",mime)\n                        .put(\"hardware\",if(Build.VERSION.SDK_INT>=29) codec.isHardwareAccelerated else JSONObject.NULL)\n                        .put(\"instances\",cap.maxSupportedInstances)\n                        .put(\"bitrate_max\",v.bitrateRange.upper).put(\"modes\",modes))\n                }\n            }\n        }\n        return JSONObject().put(\"schema\",1).put(\"encoders\",rows)\n    }\n}\n",encoding="utf-8")
change(src+"AppCatalogProvider.kt",'require(method == "refresh")','require(method == "refresh" || method == "capabilities")')
change(src+"AppCatalogProvider.kt",'val pm = ctx.packageManager','''if (method == "capabilities") {
                val file = AtomicFile(File(ctx.filesDir,"pc-encoder-capabilities.json"))
                val output = file.startWrite()
                try { output.write(EncoderProbe.report().toString().toByteArray(Charsets.UTF_8)); file.finishWrite(output) }
                catch(e:Exception) { file.failWrite(output); throw e }
                return Bundle().apply { putBoolean("ok",true) }
            }
            val pm = ctx.packageManager''')
change(src+"MainActivity.kt","DROIDDESK  /  0.11  ·  APP CATALOG","DROIDDESK  /  0.12  ·  ENCODER LAB")
