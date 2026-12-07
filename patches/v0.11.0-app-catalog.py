"""v0.11: private Android launcher labels and rendered icons, accessible only over authorized ADB."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
gradle=root/"app/build.gradle.kts"
s=gradle.read_text(encoding="utf-8")
old='versionCode = 10\n        versionName = "0.10.0"'
assert s.count(old)==1
gradle.write_text(s.replace(old,'versionCode = 11\n        versionName = "0.11.0"'),encoding="utf-8")
manifest=root/"app/src/main/AndroidManifest.xml"
s=manifest.read_text(encoding="utf-8")
assert s.count("</application>")==1
s=s.replace("</application>",'''    <provider android:name=".AppCatalogProvider"
            android:authorities="com.droiddesk.workspace.catalog"
            android:exported="true" android:permission="android.permission.DUMP" />
    </application>''')
# Add launcher visibility only if the existing manifest has neither broad visibility nor a launcher query.
if "QUERY_ALL_PACKAGES" not in s and "android.intent.category.LAUNCHER" not in s.split("<application",1)[0]:
    if "</queries>" in s:
        s=s.replace("</queries>",'<intent><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent></queries>')
    else:
        s=s.replace("<application",'<queries><intent><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent></queries>\n    <application',1)
manifest.write_text(s,encoding="utf-8")
p=root/"app/src/main/java/com/droiddesk/workspace/AppCatalogProvider.kt"
assert not p.exists()
p.write_text("package com.droiddesk.workspace\n\nimport android.content.ContentProvider\nimport android.content.ContentValues\nimport android.content.Intent\nimport android.database.Cursor\nimport android.graphics.Bitmap\nimport android.graphics.Canvas\nimport android.net.Uri\nimport android.os.Binder\nimport android.os.Bundle\nimport android.os.Process\nimport android.util.AtomicFile\nimport android.util.Base64\nimport org.json.JSONArray\nimport org.json.JSONObject\nimport java.io.ByteArrayOutputStream\nimport java.io.File\n\n/** Only an already-authorized ADB shell may refresh this debug catalog. No public file access. */\nclass AppCatalogProvider : ContentProvider() {\n    override fun onCreate() = true\n    @Synchronized\n    override fun call(method: String, arg: String?, extras: Bundle?): Bundle {\n        val ctx = requireNotNull(context)\n        val uid = Binder.getCallingUid()\n        if (uid != 2000 && uid != Process.myUid()) throw SecurityException(\"ADB shell only\")\n        require(method == \"refresh\")\n        val identity = Binder.clearCallingIdentity()\n        try {\n            val pm = ctx.packageManager\n            val intent = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)\n            val rows = JSONArray()\n            val seen = mutableSetOf<String>()\n            @Suppress(\"DEPRECATION\")\n            val activities = pm.queryIntentActivities(intent, 0).sortedBy { it.activityInfo.packageName }\n            var bytes = 0\n            for (activity in activities) {\n                val pkg = activity.activityInfo.packageName\n                if (pkg == ctx.packageName || !seen.add(pkg) || rows.length() >= 500) continue\n                val label = runCatching { activity.loadLabel(pm).toString().take(160) }.getOrDefault(pkg)\n                val icon = runCatching {\n                    val drawable = activity.loadIcon(pm)\n                    val bitmap = Bitmap.createBitmap(80, 80, Bitmap.Config.ARGB_8888)\n                    try {\n                        drawable.setBounds(0, 0, 80, 80)\n                        drawable.draw(Canvas(bitmap))\n                        val stream = ByteArrayOutputStream()\n                        bitmap.compress(Bitmap.CompressFormat.PNG, 100, stream)\n                        Base64.encodeToString(stream.toByteArray(), Base64.NO_WRAP)\n                    } finally { bitmap.recycle() }\n                }.getOrDefault(\"\")\n                val accepted = if (icon.length <= 80000 && bytes + icon.length <= 6500000) icon else \"\"\n                bytes += accepted.length\n                rows.put(JSONObject().put(\"package\",pkg).put(\"label\",label).put(\"icon\",accepted))\n            }\n            val payload = JSONObject().put(\"schema\",1).put(\"apps\",rows).toString().toByteArray(Charsets.UTF_8)\n            val file = AtomicFile(File(ctx.filesDir,\"pc-app-catalog.json\"))\n            val output = file.startWrite()\n            try { output.write(payload); file.finishWrite(output) }\n            catch (e: Exception) { file.failWrite(output); throw e }\n            return Bundle().apply { putInt(\"count\",rows.length()); putBoolean(\"ok\",true) }\n        } finally { Binder.restoreCallingIdentity(identity) }\n    }\n    override fun query(uri: Uri, projection: Array<out String>?, selection: String?, selectionArgs: Array<out String>?, sortOrder: String?): Cursor? = throw SecurityException(\"No query\")\n    override fun getType(uri: Uri): String? = null\n    override fun insert(uri: Uri, values: ContentValues?): Uri? = throw SecurityException(\"No insert\")\n    override fun update(uri: Uri, values: ContentValues?, selection: String?, selectionArgs: Array<out String>?): Int = throw SecurityException(\"No update\")\n    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?): Int = throw SecurityException(\"No delete\")\n}\n",encoding="utf-8")
p=root/"app/src/main/java/com/droiddesk/workspace/MainActivity.kt"
s=p.read_text(encoding="utf-8").replace("DROIDDESK  /  0.10  ·  SAFE WORKSPACE","DROIDDESK  /  0.11  ·  APP CATALOG")
p.write_text(s,encoding="utf-8")
print("v0.11 catalog overlay applied")
