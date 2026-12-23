package com.droiddesk.workspace

import android.content.ContentProvider
import android.content.ContentValues
import android.content.Intent
import android.database.Cursor
import android.graphics.Bitmap
import android.graphics.Canvas
import android.net.Uri
import android.os.Binder
import android.os.Bundle
import android.os.ParcelFileDescriptor
import android.os.Process
import android.util.AtomicFile
import android.util.Base64
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File

/** Only an already-authorized ADB shell may refresh this debug catalog. No public file access. */
class AppCatalogProvider : ContentProvider() {
    override fun onCreate() = true

    /** "content read" từ ADB: chỉ đọc được hai tệp báo cáo (danh sách ứng dụng, khả năng mã hoá). */
    override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor {
        val uid = Binder.getCallingUid()
        if (uid != 2000 && uid != Process.myUid()) throw SecurityException("ADB shell only")
        if (mode != "r") throw SecurityException("Read only")
        val name = uri.pathSegments.singleOrNull()
        if (name == null || !PcBridge.readable(name)) throw java.io.FileNotFoundException("Unknown file")
        return ParcelFileDescriptor.open(File(requireNotNull(context).filesDir, name), ParcelFileDescriptor.MODE_READ_ONLY)
    }

    override fun call(method: String, arg: String?, extras: Bundle?): Bundle {
        val ctx = requireNotNull(context)
        val uid = Binder.getCallingUid()
        if (uid != 2000 && uid != Process.myUid()) throw SecurityException("ADB shell only")
        require(method in METHODS)
        // Bộ điều khiển cửa sổ (WmHelper, uid shell) lấy lệnh / trả kết quả. Không giữ khoá: wmTake chờ tới 1 giây.
        if (method == "wmTake") {
            val p = WmQueue.shared.take(1_000) ?: return Bundle()
            return Bundle().apply { putLong("id", p.id); putString("cmd", p.line) }
        }
        if (method == "wmReply") {
            val id = requireNotNull(arg?.toLongOrNull())
            WmQueue.shared.reply(id, extras?.getString("out") ?: "err empty")
            return Bundle().apply { putBoolean("ok", true) }
        }
        return work(ctx, method, arg)
    }

    @Synchronized
    private fun work(ctx: android.content.Context, method: String, arg: String?): Bundle {
        val identity = Binder.clearCallingIdentity()
        try {
            // Máy tính đang chờ: nhận tên máy, trả lựa chọn trên điện thoại (tự mở, vừa bấm "Mở Desktop trên máy tính").
            if (method == "pcHello") {
                val answer = PcLink.shared.hello(arg.orEmpty())
                val p = ctx.getSharedPreferences(PcLink.PREFS, android.content.Context.MODE_PRIVATE)
                return Bundle().apply { putBoolean("open", answer); putBoolean("auto", p.getBoolean(PcLink.AUTO_CONNECT, true) && p.getBoolean(PcLink.AUTO_OPEN, true)) }
            }
            // Cầu nối máy tính ↔ Desktop (thay "run-as", bị chặn trên bản phát hành).
            if (method == "bridgeInit") { PcBridge.init(ctx.filesDir, requireNotNull(arg)); return Bundle().apply { putBoolean("ok", true) } }
            if (method == "bridgePoll") {
                val r = PcBridge.poll(ctx.filesDir, requireNotNull(arg)) ?: return Bundle().apply { putBoolean("ok", false) }
                return Bundle().apply { putString("r", r) }
            }
            if (method == "capabilities") {
                val file = AtomicFile(File(ctx.filesDir,"pc-encoder-capabilities.json"))
                val output = file.startWrite()
                try { output.write(EncoderProbe.report().toString().toByteArray(Charsets.UTF_8)); file.finishWrite(output) }
                catch(e:Exception) { file.failWrite(output); throw e }
                return Bundle().apply { putBoolean("ok",true) }
            }
            val pm = ctx.packageManager
            val intent = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
            val rows = JSONArray()
            val seen = mutableSetOf<String>()
            @Suppress("DEPRECATION")
            val activities = pm.queryIntentActivities(intent, 0).sortedBy { it.activityInfo.packageName }
            var bytes = 0
            for (activity in activities) {
                val pkg = activity.activityInfo.packageName
                if (pkg == ctx.packageName || !seen.add(pkg) || rows.length() >= 500) continue
                val label = runCatching { activity.loadLabel(pm).toString().take(160) }.getOrDefault(pkg)
                val icon = runCatching {
                    val drawable = activity.loadIcon(pm)
                    val bitmap = Bitmap.createBitmap(80, 80, Bitmap.Config.ARGB_8888)
                    try {
                        drawable.setBounds(0, 0, 80, 80)
                        drawable.draw(Canvas(bitmap))
                        val stream = ByteArrayOutputStream()
                        bitmap.compress(Bitmap.CompressFormat.PNG, 100, stream)
                        Base64.encodeToString(stream.toByteArray(), Base64.NO_WRAP)
                    } finally { bitmap.recycle() }
                }.getOrDefault("")
                val accepted = if (icon.length <= 80000 && bytes + icon.length <= 6500000) icon else ""
                bytes += accepted.length
                rows.put(JSONObject().put("package",pkg).put("label",label).put("icon",accepted))
            }
            val payload = JSONObject().put("schema",1).put("apps",rows).toString().toByteArray(Charsets.UTF_8)
            val file = AtomicFile(File(ctx.filesDir,"pc-app-catalog.json"))
            val output = file.startWrite()
            try { output.write(payload); file.finishWrite(output) }
            catch (e: Exception) { file.failWrite(output); throw e }
            return Bundle().apply { putInt("count",rows.length()); putBoolean("ok",true) }
        } finally { Binder.restoreCallingIdentity(identity) }
    }
    companion object {
        val METHODS = setOf("refresh", "capabilities", "bridgeInit", "bridgePoll", "wmTake", "wmReply", "pcHello")
    }

    override fun query(uri: Uri, projection: Array<out String>?, selection: String?, selectionArgs: Array<out String>?, sortOrder: String?): Cursor? = throw SecurityException("No query")
    override fun getType(uri: Uri): String? = null
    override fun insert(uri: Uri, values: ContentValues?): Uri? = throw SecurityException("No insert")
    override fun update(uri: Uri, values: ContentValues?, selection: String?, selectionArgs: Array<out String>?): Int = throw SecurityException("No update")
    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?): Int = throw SecurityException("No delete")
}
