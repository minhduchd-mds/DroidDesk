package com.droiddesk.workspace

import android.media.MediaCodecInfo
import android.media.MediaCodecList
import android.os.Build
import org.json.JSONArray
import org.json.JSONObject

object EncoderProbe {
    fun report(): JSONObject {
        val rows=JSONArray()
        val sizes=listOf(1280 to 720,1920 to 1080,2560 to 1440,3840 to 2160,720 to 1280,1080 to 1920,1440 to 2560,2160 to 3840)
        for (codec in MediaCodecList(MediaCodecList.REGULAR_CODECS).codecInfos) {
            if (!codec.isEncoder || (Build.VERSION.SDK_INT>=29 && codec.isAlias)) continue
            for (mime in listOf("video/avc","video/hevc")) {
                if (!codec.supportedTypes.any{it.equals(mime,true)}) continue
                runCatching {
                    val cap=codec.getCapabilitiesForType(mime)
                    if (!cap.colorFormats.contains(MediaCodecInfo.CodecCapabilities.COLOR_FormatSurface)) return@runCatching
                    val v=cap.videoCapabilities
                    val modes=JSONArray()
                    for ((w,h) in sizes) for (fps in listOf(30,60)) {
                        if (runCatching{v.areSizeAndRateSupported(w,h,fps.toDouble())}.getOrDefault(false))
                            modes.put("$w x $h @ $fps".replace(" ",""))
                    }
                    rows.put(JSONObject().put("name",codec.name).put("mime",mime)
                        .put("hardware",if(Build.VERSION.SDK_INT>=29) codec.isHardwareAccelerated else JSONObject.NULL)
                        .put("instances",cap.maxSupportedInstances)
                        .put("bitrate_max",v.bitrateRange.upper).put("modes",modes))
                }
            }
        }
        return JSONObject().put("schema",1).put("encoders",rows)
    }
}
