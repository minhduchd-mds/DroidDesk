package com.droiddesk.workspace

import android.app.AlertDialog
import android.content.Intent
import android.graphics.Color
import android.media.AudioManager
import android.provider.DocumentsContract
import android.provider.Settings
import android.text.Editable
import android.text.TextWatcher
import android.view.Gravity
import android.view.View
import android.view.inputmethod.InputMethodManager
import android.widget.*
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** Nội dung các cửa sổ của Desktop theo Figma: Ứng dụng (C2, G1), Tập tin (C3, G2), Cài đặt (C4, G4), Điều khiển (G5), Thông báo. */
internal class DeskPanels(private val a: DesktopActivity) {
    private fun dp(n: Int) = Ui.dp(a, n)
    private val desk get() = a.desk

    // ---------- thành phần dùng chung ----------
    private fun search(pal: DeskPalette, hint: String, onText: (String) -> Unit): View = Ui.row(a).apply {
        background = Ui.shape(a, pal.field, 20).apply { setStroke(dp(1), pal.fieldLine) }; setPadding(dp(12), 0, dp(12), 0)
        addView(lineIcon(a, "search", pal.muted, 20))
        addView(EditText(a).apply {
            this.hint = hint; setHintTextColor(pal.muted); setTextColor(pal.text); textSize = 14f; background = null; setSingleLine(); setPadding(dp(8), 0, dp(8), 0)
            addTextChangedListener(object : TextWatcher {
                override fun beforeTextChanged(s: CharSequence?, st: Int, c: Int, n: Int) = Unit
                override fun onTextChanged(s: CharSequence?, st: Int, b: Int, c: Int) = onText(s?.toString().orEmpty())
                override fun afterTextChanged(s: Editable?) = Unit
            })
        }, LinearLayout.LayoutParams(0, -1, 1f))
    }
    private fun button(pal: DeskPalette, label: String, main: Boolean = false, action: () -> Unit) = deskText(a, label, 14f, if (main) Color.WHITE else pal.text, main).apply {
        gravity = Gravity.CENTER; setPadding(dp(16), 0, dp(16), 0); isClickable = true; isFocusable = true
        background = if (main) DeskPalette.blueGradient(a, 8) else Ui.shape(a, pal.control, 8); setOnClickListener { action() }
    }
    private fun sideItem(side: LinearLayout, pal: DeskPalette, label: String, icon: String?, selected: Boolean, action: () -> Unit) {
        val row = Ui.row(a).apply { contentDescription = label; setPadding(dp(8), 0, dp(8), 0) }
        pressable(a, row, pal, 8, if (selected) pal.sideSelect else Color.TRANSPARENT); row.setOnClickListener { action() }
        if (icon != null) row.addView(lineIcon(a, icon, if (pal.glass) Color.WHITE else DeskPalette.BLUE2, 20).apply { (layoutParams as LinearLayout.LayoutParams).rightMargin = dp(8) })
        row.addView(deskText(a, label, 14f, pal.text, selected)); side.addView(row, LinearLayout.LayoutParams(-1, dp(if (a.onPhone) 32 else 28)))
    }
    private fun sideTitle(side: LinearLayout, pal: DeskPalette, label: String) = side.addView(deskText(a, label, 12f, pal.muted, true).apply { setPadding(dp(8), dp(12), 0, dp(4)) })
    /** Thanh bên bên trái (nền do khung cửa sổ vẽ) + vùng nội dung cuộn được. */
    private fun split(body: LinearLayout): Pair<LinearLayout, LinearLayout> {
        val side = Ui.column(a).apply { setPadding(dp(12), 0, dp(12), dp(12)) }; val content = Ui.column(a).apply { setPadding(dp(20), 0, dp(20), dp(20)) }
        val row = Ui.row(a).apply { gravity = Gravity.TOP }
        row.addView(ScrollView(a).apply { addView(side); isVerticalScrollBarEnabled = false }, LinearLayout.LayoutParams(dp(MX.SIDEBAR_W), -1))
        row.addView(ScrollView(a).apply { addView(content) }, LinearLayout.LayoutParams(0, -1, 1f))
        body.addView(row, LinearLayout.LayoutParams(-1, -1)); return side to content
    }
    /** Nhóm hàng cài đặt: nền xám rất nhạt, vạch ngăn giữa các hàng. */
    private inner class Group(parent: LinearLayout, private val pal: DeskPalette) {
        private val box = Ui.column(a).apply { background = Ui.shape(a, pal.group, 12); setPadding(dp(12), 0, dp(12), 0) }
        init { parent.addView(box, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(12) }) }
        private fun row(title: String, sub: String?, end: View?, action: (() -> Unit)?) {
            if (box.childCount > 0) box.addView(View(a).apply { setBackgroundColor(pal.line) }, LinearLayout.LayoutParams(-1, dp(1)))
            val row = Ui.row(a).apply { minimumHeight = dp(44); setPadding(0, dp(8), 0, dp(8)) }
            val texts = Ui.column(a); texts.addView(deskText(a, title, 14f, pal.text))
            if (!sub.isNullOrEmpty()) texts.addView(deskText(a, sub, 12f, pal.muted).apply { maxLines = 3 })
            row.addView(texts, LinearLayout.LayoutParams(0, -2, 1f).apply { rightMargin = dp(12) })
            if (end != null) row.addView(end)
            if (action != null) { row.isClickable = true; row.isFocusable = true; row.contentDescription = title; row.setOnClickListener { action() } }
            box.addView(row, LinearLayout.LayoutParams(-1, -2))
        }
        fun info(title: String, sub: String? = null, value: String = "") = row(title, sub, deskText(a, value, 14f, pal.muted), null)
        fun link(title: String, sub: String? = null, action: () -> Unit) = row(title, sub, lineIcon(a, "chevron", pal.muted, 16), action)
        fun toggle(title: String, sub: String?, on: Boolean, change: (Boolean) -> Unit) = row(title, sub, blueSwitch(a, title, on, change), null)
        fun select(title: String, sub: String?, options: List<String>, current: Int, pick: (Int) -> Unit) {
            val chip = Ui.row(a).apply { background = Ui.shape(a, pal.control, 8); setPadding(dp(12), 0, dp(8), 0); isClickable = true; isFocusable = true; contentDescription = "$title: ${options.getOrNull(current) ?: ""}"; minimumWidth = dp(180); minimumHeight = dp(28) }
            chip.addView(deskText(a, options.getOrNull(current) ?: "Tự động", 14f, pal.text), LinearLayout.LayoutParams(0, -2, 1f)); chip.addView(lineIcon(a, "chevron", pal.muted, 12).apply { rotation = 90f })
            chip.setOnClickListener { v -> a.popup(v, options.mapIndexed { i, o -> o to { pick(i) } }) }
            row(title, sub, chip.also { it.layoutParams = LinearLayout.LayoutParams(dp(180), dp(28)) }, null)
        }
    }

    // ---------- Ứng dụng ----------
    fun apps(body: LinearLayout, pal: DeskPalette, split: Boolean) {
        val all = AppCatalog(a).list(); val grid = Ui.column(a).apply { setPadding(0, dp(8), 0, dp(12)) }; val cols = 8
        fun render(q: String) {
            grid.removeAllViews(); val found = all.filter { q.isBlank() || it.name.contains(q.trim(), true) }
            if (found.isEmpty()) grid.addView(deskText(a, if (all.isEmpty()) "Chưa đọc được danh sách ứng dụng" else "Không tìm thấy ứng dụng", 14f, pal.muted).apply { gravity = Gravity.CENTER }, LinearLayout.LayoutParams(-1, dp(120)))
            found.chunked(cols).forEach { line ->
                val row = Ui.row(a)
                line.forEach { app ->
                    val cell = Ui.column(a).apply { gravity = Gravity.CENTER_HORIZONTAL; contentDescription = app.name; tooltipText = app.name; setPadding(dp(4), dp(8), dp(4), dp(8)) }
                    pressable(a, cell, pal, 12); cell.setOnClickListener { a.launchApp(app, split) }; cell.setOnLongClickListener { a.togglePin(app); true }
                    val s = if (a.onPhone) 44 else 56
                    cell.addView(ImageView(a).apply { setImageDrawable(app.icon) }, LinearLayout.LayoutParams(dp(s), dp(s)))
                    cell.addView(deskText(a, app.name, 12f, pal.text).apply { gravity = Gravity.CENTER; setPadding(0, dp(4), 0, 0) }, LinearLayout.LayoutParams(-1, -2)); row.addView(cell, LinearLayout.LayoutParams(0, -2, 1f))
                }
                repeat(cols - line.size) { row.addView(View(a), LinearLayout.LayoutParams(0, 1, 1f)) }
                grid.addView(row, LinearLayout.LayoutParams(-1, -2))
            }
        }
        body.setPadding(dp(20), dp(if (a.onPhone) 4 else 16), dp(8), 0)
        body.addView(search(pal, "Tìm ứng dụng, tính năng…   " + if (desk.windows) "Ctrl K" else "⌘K") { render(it) }, LinearLayout.LayoutParams(-1, dp(40)).apply { rightMargin = dp(12) })
        body.addView(ScrollView(a).apply { addView(grid) }, LinearLayout.LayoutParams(-1, 0, 1f)); render("")
    }

    // ---------- Tập tin ----------
    private val media = "com.android.providers.media.documents"
    fun files(body: LinearLayout, pal: DeskPalette) {
        val (side, content) = split(body)
        sideItem(side, pal, "Gần đây", "clock", false) { a.pick("*/*") }; sideItem(side, pal, "Chép với máy tính", "share", false) { a.shareWithPc() }
        sideTitle(side, pal, "Yêu thích")
        sideItem(side, pal, "Tài liệu", "doc", false) { a.browse(media, "documents_root") }; sideItem(side, pal, "Tải xuống", "download", false) { a.browse("com.android.providers.downloads.documents", "downloads") }
        sideItem(side, pal, "Hình ảnh", "image", false) { a.browse(media, "images_root") }; sideItem(side, pal, "Video", "video", false) { a.browse(media, "videos_root") }; sideItem(side, pal, "Âm thanh", "music", false) { a.browse(media, "audio_root") }
        sideTitle(side, pal, "Vị trí")
        sideItem(side, pal, "Thư mục đã chọn", "folder", desk.folder != null) { a.pickFolder() }; sideItem(side, pal, "Bộ nhớ điện thoại", "phone", false) { a.browse("com.android.externalstorage.documents", "primary") }
        val tree = desk.folder?.let { android.net.Uri.parse(it) }
        if (tree == null) {
            // Android không cho đọc tệp của người dùng khi chưa được chọn: nói rõ thay vì hiện danh sách giả.
            content.addView(deskText(a, "Chọn một thư mục để xem tệp ngay tại đây", 16f, pal.text, true).apply { setPadding(0, dp(12), 0, dp(4)) })
            content.addView(deskText(a, "DroidDesk chỉ đọc thư mục bạn cho phép. Các mục bên trái mở bằng trình quản lý tệp của Android.", 14f, pal.muted).apply { maxLines = 4; setPadding(0, 0, 0, dp(16)) })
            content.addView(button(pal, "Chọn thư mục…", true) { a.pickFolder() }, LinearLayout.LayoutParams(-2, dp(36))); return
        }
        val list = Ui.column(a); var rows = emptyList<FileRow>()
        fun cell(text: String, weight: Float, color: Int, strong: Boolean = false) = deskText(a, text, 14f, color, strong).apply { layoutParams = LinearLayout.LayoutParams(0, -2, weight) }
        fun render(q: String) {
            list.removeAllViews()
            rows.filter { q.isBlank() || it.name.contains(q.trim(), true) }.forEachIndexed { i, f ->
                val row = Ui.row(a).apply { setPadding(dp(8), 0, dp(8), 0); contentDescription = f.name }; pressable(a, row, pal, 8, if (i % 2 == 1) pal.group else Color.TRANSPARENT)
                row.setOnClickListener { if (f.folder) a.startOnDesk(Intent(Intent.ACTION_VIEW).setDataAndType(f.uri, f.type).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION), "Không mở được thư mục") else a.view(f.uri, f.type) }
                row.addView(lineIcon(a, if (f.folder) "folder" else f.icon, DeskPalette.BLUE, 20).apply { (layoutParams as LinearLayout.LayoutParams).rightMargin = dp(8) })
                row.addView(cell(f.name, 3f, pal.text)); row.addView(cell(f.size, 1f, pal.muted)); row.addView(cell(f.date, 1f, pal.muted)); row.addView(cell(f.kind, 1f, pal.muted)); list.addView(row, LinearLayout.LayoutParams(-1, dp(32)))
            }
            if (list.childCount == 0) list.addView(deskText(a, "Không có tệp phù hợp", 14f, pal.muted).apply { setPadding(dp(8), dp(12), 0, 0) })
        }
        content.addView(search(pal, "Tìm trong thư mục") { render(it) }, LinearLayout.LayoutParams(-1, dp(36)).apply { bottomMargin = dp(8) })
        content.addView(Ui.row(a).apply { setPadding(dp(36), 0, dp(8), dp(4)); listOf("Tên" to 3f, "Kích thước" to 1f, "Sửa đổi" to 1f, "Loại" to 1f).forEach { (t, w) -> addView(deskText(a, t, 12f, pal.muted, true), LinearLayout.LayoutParams(0, -2, w)) } })
        list.addView(deskText(a, "Đang đọc thư mục…", 14f, pal.muted)); content.addView(list)
        content.addView(deskText(a, "Chép tệp với máy tính: chọn “Chép với máy tính” ở thanh bên.", 12f, pal.muted).apply { setPadding(dp(8), dp(12), 0, 0) })
        kotlin.concurrent.thread(name = "files") {
            val found = runCatching { listFolder(tree) }
            a.handler.post { if (found.isFailure) { desk.folder = null; a.note("Không còn quyền đọc thư mục này. Chọn lại thư mục.") } else { rows = found.getOrThrow(); render("") } }
        }
    }
    private class FileRow(val name: String, val size: String, val date: String, val kind: String, val icon: String, val type: String, val uri: android.net.Uri) { val folder get() = type == DocumentsContract.Document.MIME_TYPE_DIR }
    private fun listFolder(tree: android.net.Uri): List<FileRow> {
        val d = DocumentsContract.Document.COLUMN_DOCUMENT_ID; val fmt = SimpleDateFormat("dd/MM/yyyy", Locale("vi", "VN"))
        val cols = arrayOf(d, DocumentsContract.Document.COLUMN_DISPLAY_NAME, DocumentsContract.Document.COLUMN_SIZE, DocumentsContract.Document.COLUMN_LAST_MODIFIED, DocumentsContract.Document.COLUMN_MIME_TYPE)
        val out = ArrayList<Pair<Long, FileRow>>()
        requireNotNull(a.contentResolver.query(DocumentsContract.buildChildDocumentsUriUsingTree(tree, DocumentsContract.getTreeDocumentId(tree)), cols, null, null, null)).use { c ->
            while (c.moveToNext() && out.size < 500) {
                val type = c.getString(4) ?: "*/*"; val folder = type == DocumentsContract.Document.MIME_TYPE_DIR; val main = type.substringBefore('/')
                val (kind, icon) = when { folder -> "Thư mục" to "folder"; main == "image" -> "Ảnh" to "image"; main == "video" -> "Video" to "video"; main == "audio" -> "Âm thanh" to "music"; type.endsWith("package-archive") -> "Gói Android" to "android"; else -> (c.getString(1) ?: "").substringAfterLast('.', "Tệp").uppercase().take(6) to "doc" }
                out += c.getLong(3) to FileRow(c.getString(1) ?: "?", if (folder) "—" else android.text.format.Formatter.formatShortFileSize(a, c.getLong(2)), if (c.getLong(3) > 0) fmt.format(Date(c.getLong(3))) else "—", kind, icon, type, DocumentsContract.buildDocumentUriUsingTree(tree, c.getString(0)))
            }
        }
        return out.sortedWith(compareByDescending<Pair<Long, FileRow>> { it.second.folder }.thenByDescending { it.first }).map { it.second }
    }

    // ---------- Cài đặt ----------
    private val sections = listOf("" to listOf("general" to "Chung", "connect" to "Kết nối thiết bị"), "Màn hình" to listOf("display" to "Hiển thị", "sound" to "Âm thanh", "input" to "Bàn phím & Chuột"), "Khác" to listOf("advanced" to "Nâng cao"))
    fun settings(body: LinearLayout, pal: DeskPalette, start: String) {
        val (side, content) = split(body)
        fun show(key: String) {
            side.removeAllViews(); content.removeAllViews()
            sections.forEach { (title, items) -> if (title.isNotEmpty()) sideTitle(side, pal, title); items.forEach { (k, t) -> sideItem(side, pal, t, null, k == key) { show(k) } } }
            content.addView(deskText(a, sections.flatMap { it.second }.first { it.first == key }.second, 18f, pal.text, true).apply { setPadding(0, dp(4), 0, dp(12)) }); fill(content, pal, key)
        }
        show(start)
    }
    private fun rebuild(section: String) { a.buildDesktop(); a.openSettings(section) }
    private fun system(action: String, fail: String) = a.startOnDesk(Intent(action), fail)
    private fun fill(c: LinearLayout, pal: DeskPalette, key: String) {
        val conn = a.getSharedPreferences(PcLink.PREFS, android.content.Context.MODE_PRIVATE)
        when (key) {
            "general" -> {
                Group(c, pal).apply {
                    toggle("Tự động mở Desktop trên máy tính", "Khi cắm vào máy tính đã tin cậy", conn.getBoolean(PcLink.AUTO_OPEN, true)) { conn.edit().putBoolean(PcLink.AUTO_OPEN, it).apply() }
                    toggle("Tự mở khi cắm màn hình ngoài", "Màn hình HDMI hoặc USB-C", conn.getBoolean("auto_launch", false)) { conn.edit().putBoolean("auto_launch", it).apply() }
                }
                Group(c, pal).apply { link("Ngôn ngữ", "Tiếng Việt") { system(Settings.ACTION_LOCALE_SETTINGS, "Không mở được cài đặt ngôn ngữ") }; link("Giới thiệu DroidDesk") { about() } }
            }
            "connect" -> Group(c, pal).apply {
                info("Điện thoại", value = a.deviceName()); info("Màn hình Desktop", value = a.displaySpec())
                info("Máy tính", value = if (a.isPcDisplay()) PcLink.shared.name.ifEmpty { "Đang kết nối" } else if (a.onPhone) "Đang dùng trên điện thoại" else "Màn hình ngoài")
                link("Tùy chọn nhà phát triển") { system(Settings.ACTION_APPLICATION_DEVELOPMENT_SETTINGS, "Hãy mở Tùy chọn nhà phát triển trong Cài đặt") }
            }
            "display" -> {
                Group(c, pal).apply {
                    if (a.isPcDisplay()) {
                        val w = a.engine.manager.getDisplay(a.requestedDisplay)?.mode?.physicalWidth ?: 0
                        val names = listOf("Tự động · khớp cửa sổ", "4K · 3840 × 2160", "2K · 2560 × 1440", "Full HD · 1920 × 1080", "HD · 1280 × 720")
                        select("Độ phân giải", "Tự động là mượt và nét nhất. 4K nặng, điện thoại dễ giật.", names, when (w) { 3840 -> 1; 2560 -> 2; 1920 -> 3; 1280 -> 4; else -> 0 }) { i ->
                            if (a.sendPc("com.droiddesk." + listOf("resauto", "res2160", "res1440", "res1080", "res720")[i])) a.note("Đang mở lại Desktop ở ${names[i].substringBefore(" ·")}…") else showText("Độ phân giải", "Chưa liên lạc được với DroidDesk trên máy tính. Thử lại sau vài giây.")
                        }
                    } else info("Độ phân giải", value = a.displaySpec())
                    select("Kiểu Desktop", null, listOf("macOS", "Windows"), if (desk.windows) 1 else 0) { desk.style = if (it == 1) "windows" else "mac"; rebuild("display") }
                    select("Giao diện", null, listOf("Sáng", "Tối"), if (desk.dark) 1 else 0) { desk.theme = if (it == 1) "dark" else "light"; rebuild("display") }
                    select("Hình nền", null, listOf("Lụa xanh", "Đêm xanh", "Aurora", "Sóng xanh"), desk.wallpaper.coerceIn(0, 3)) { desk.wallpaper = it; rebuild("display") }
                }
                Group(c, pal).apply {
                    if (a.onPhone) toggle("Hiển thị Dock", null, desk.dock) { desk.dock = it; rebuild("display") }
                    else if (a.freeformOn()) info("Cửa sổ tự do (freeform)", "Ứng dụng mở thành cửa sổ. Tắt trong Tùy chọn nhà phát triển.", "Đang bật") else link("Cửa sổ tự do (freeform)", "Mở ứng dụng thành cửa sổ · đang tắt") { a.showFreeformAlert() }
                    toggle("Kéo giãn cửa sổ ứng dụng", "Kéo cạnh hoặc góc để đổi kích thước", desk.resize) { desk.resize = it }
                    toggle("Hiện thông báo nhỏ trên Desktop", null, desk.notify) { desk.notify = it }
                }
                c.addView(button(pal, "Khôi phục mặc định") { desk.reset(); rebuild("display") }, LinearLayout.LayoutParams(-2, dp(32)).apply { gravity = Gravity.END })
            }
            "sound" -> Group(c, pal).apply { info("Âm thanh ra máy tính", "Khi mở từ DroidDesk trên máy tính, âm thanh phát trên loa máy tính. Đổi trong Cài đặt của DroidDesk trên máy tính."); link("Cài đặt âm thanh Android") { system(Settings.ACTION_SOUND_SETTINGS, "Không mở được cài đặt âm thanh") } }
            "input" -> Group(c, pal).apply {
                val mod = if (desk.windows) "Ctrl" else "⌘ / Ctrl"
                listOf("Mở Ứng dụng, tìm nhanh" to "$mod + K", "Tập tin" to "Ctrl + Shift + F", "Cài đặt" to "Ctrl + ,", "Đóng cửa sổ DroidDesk" to "Ctrl + W", "Phóng to, thu về" to "Nhấp đúp thanh tiêu đề", "Quay lại" to "Chuột phải", "Màn hình chính" to "Chuột giữa").forEach { (t, v) -> info(t, value = v) }
            }
            else -> Group(c, pal).apply { link("Sao chép thông tin chẩn đoán") { copyReport() }; info("Phiên Desktop", value = "Màn hình ${a.displayId()} · Android ${android.os.Build.VERSION.RELEASE}"); link("Đóng Desktop") { a.finishAndRemoveTask() } }
        }
    }

    // ---------- Điều khiển (G5) ----------
    fun control(body: LinearLayout, pal: DeskPalette) {
        body.setPadding(dp(16), dp(8), dp(16), dp(12)); val audio = a.getSystemService(AudioManager::class.java)
        fun percent() = audio?.let { "${it.getStreamVolume(AudioManager.STREAM_MUSIC) * 100 / it.getStreamMaxVolume(AudioManager.STREAM_MUSIC).coerceAtLeast(1)}%" } ?: "—"
        fun tile(icon: String, title: String, sub: () -> String, action: () -> Unit): View = Ui.column(a).apply {
            setPadding(dp(12), dp(8), dp(12), dp(8)); gravity = Gravity.CENTER_VERTICAL; contentDescription = title; addView(lineIcon(a, icon, if (pal.glass) Color.WHITE else DeskPalette.BLUE2, 20)); addView(deskText(a, title, 14f, pal.text, true))
            val s = deskText(a, sub(), 12f, pal.muted); addView(s); pressable(a, this, pal, 12, pal.group); setOnClickListener { action(); s.postDelayed({ s.text = sub() }, 300) }
        }
        val tiles = listOf(tile("monitor", "Trình chiếu", { "Chọn màn hình" }) { system(Settings.ACTION_CAST_SETTINGS, "Máy không có tính năng truyền màn hình") },
            tile("keyboard", "Bàn phím", { "Đổi bàn phím" }) { a.getSystemService(InputMethodManager::class.java)?.showInputMethodPicker() },
            tile("volume", "Âm lượng", { percent() }) { audio?.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_SAME, AudioManager.FLAG_SHOW_UI) },
            tile("bell", "Thông báo", { if (desk.notify) "Đã bật" else "Đã tắt" }) { desk.notify = !desk.notify })
        val left = Ui.column(a)
        tiles.chunked(2).forEach { pair -> val r = Ui.row(a); pair.forEachIndexed { i, t -> r.addView(t, LinearLayout.LayoutParams(0, -1, 1f).apply { if (i == 0) rightMargin = dp(8) }) }; left.addView(r, LinearLayout.LayoutParams(-1, 0, 1f).apply { bottomMargin = dp(8) }) }
        val right = Ui.column(a)
        right.addView(Ui.column(a).apply { background = Ui.shape(a, pal.group, 12); setPadding(dp(12), dp(12), dp(12), dp(12)); addView(deskText(a, if (a.onPhone) "Desktop trên điện thoại" else "Desktop trên máy tính", 14f, pal.text, true)); addView(deskText(a, a.deviceName() + " · " + a.displaySpec(), 12f, pal.muted).apply { maxLines = 2 }) }, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(8) })
        if (a.onPhone) right.addView(button(pal, "Mở trên máy tính", true) { if (PcLink.shared.connected()) { PcLink.shared.requestOpen(); a.note("Máy tính đang mở Desktop…") } else showText("Mở trên máy tính", "Cắm cáp USB vào máy tính và mở DroidDesk trên máy tính.") }, LinearLayout.LayoutParams(-1, dp(44)).apply { bottomMargin = dp(8) })
        right.addView(button(pal, if (a.onPhone) "Thoát Desktop" else "Đóng Desktop") { a.finishAndRemoveTask() }, LinearLayout.LayoutParams(-1, dp(44)))
        body.addView(Ui.row(a).apply { gravity = Gravity.TOP; addView(left, LinearLayout.LayoutParams(0, -1, 1f).apply { rightMargin = dp(12) }); addView(right, LinearLayout.LayoutParams(0, -1, 1f)) }, LinearLayout.LayoutParams(-1, -1))
    }

    /**
     * Trung tâm điều khiển thả xuống dưới thanh trên (Figma C1 · Desktop action): ô kết nối, âm lượng, độ sáng.
     * Ô xanh là đang bật. Android không cho ứng dụng tự bật tắt mạng nên bấm vào sẽ mở đúng trang cài đặt.
     */
    @android.annotation.SuppressLint("ClickableViewAccessibility")
    fun controlCenter(): View {
        val pal = DeskPalette(desk.dark); val ink = pal.ccOff
        fun face(radius: Int) = android.graphics.drawable.GradientDrawable().apply { setColor(pal.ccFace); cornerRadius = dp(radius).toFloat(); setStroke(dp(1), pal.line) }
        fun on(key: String) = runCatching { Settings.Global.getInt(a.contentResolver, key, 0) != 0 }.getOrDefault(false)
        val row = Ui.row(a).apply { clipChildren = false; clipToPadding = false }
        val net = FrameLayout(a).apply { background = face(20); elevation = dp(4).toFloat() }
        fun knob(x: Int, y: Int, size: Int, label: String, icon: android.graphics.drawable.Drawable, color: Int, action: () -> Unit) = net.addView(FrameLayout(a).apply {
            contentDescription = label; tooltipText = label; pressable(a, this, pal, MX.R_PILL, color); setOnClickListener { a.closeFlyout(); action() }
            val inner = if (size > 20) dp(16) else dp(8); addView(ImageView(a).apply { setImageDrawable(icon) }, FrameLayout.LayoutParams(inner, inner, Gravity.CENTER))
        }, FrameLayout.LayoutParams(dp(size), dp(size)).apply { leftMargin = dp(x); topMargin = dp(y) })
        val blue = MX.CC_BLUE; val green = MX.CC_GREEN; val off = pal.ccOffIcon
        fun tone(k: Boolean) = if (k) Color.WHITE else off
        val plane = on("airplane_mode_on"); val wifi = on("wifi_on"); val data = on("mobile_data") && !plane; val bt = on("bluetooth_on")
        knob(8, 8, 32, "Chế độ máy bay", LineIcon("airplane", tone(plane)), if (plane) MX.CC_ORANGE else ink) { system(Settings.ACTION_AIRPLANE_MODE_SETTINGS, "Không mở được cài đặt máy bay") }
        knob(48, 8, 32, "Chép tệp với máy tính", LineIcon("share", off), ink) { a.shareWithPc() }
        knob(8, 48, 32, "Wi-Fi", tinted(a, R.drawable.ic_menu_wifi, tone(wifi)), if (wifi) blue else ink) { system(Settings.ACTION_WIFI_SETTINGS, "Không mở được cài đặt Wi-Fi") }
        knob(48, 48, 14, "Dữ liệu di động", LineIcon("cell", tone(data)), if (data) green else ink) { system(Settings.ACTION_DATA_ROAMING_SETTINGS, "Không mở được cài đặt mạng di động") }
        knob(66, 48, 14, "Bluetooth", tinted(a, R.drawable.ic_cc_bluetooth, tone(bt)), if (bt) blue else ink) { system(Settings.ACTION_BLUETOOTH_SETTINGS, "Không mở được cài đặt Bluetooth") }
        knob(48, 66, 14, "Trình chiếu", tinted(a, R.drawable.ic_cast, off), ink) { system(Settings.ACTION_CAST_SETTINGS, "Máy không có tính năng truyền màn hình") }
        knob(66, 66, 14, "Mạng và Internet", LineIcon("globe", off), ink) { system(Settings.ACTION_WIRELESS_SETTINGS, "Không mở được cài đặt mạng") }
        row.addView(net, LinearLayout.LayoutParams(dp(88), dp(88)))
        val audio = a.getSystemService(AudioManager::class.java); val most = audio?.getStreamMaxVolume(AudioManager.STREAM_MUSIC)?.coerceAtLeast(1) ?: 1
        val track = { face(MX.R_PILL).apply { setColor(pal.ccTrack) } }
        val volume = LevelPill(a, (audio?.getStreamVolume(AudioManager.STREAM_MUSIC) ?: 0) / most.toFloat(), R.drawable.ic_cc_speaker, pal)
        volume.contentDescription = "Âm lượng"; volume.tooltipText = "Âm lượng"; volume.background = track(); volume.elevation = dp(4).toFloat()
        volume.onLevel = { v -> runCatching { audio?.setStreamVolume(AudioManager.STREAM_MUSIC, Math.round(v * most), 0) } }
        row.addView(volume, LinearLayout.LayoutParams(dp(40), dp(88)).apply { leftMargin = dp(4) })
        val bright = LevelPill(a, 0.6f, R.drawable.ic_cc_sun, pal).apply { contentDescription = "Độ sáng điện thoại"; tooltipText = "Độ sáng điện thoại"; background = track(); elevation = dp(4).toFloat() }
        // Đổi độ sáng cần quyền sửa cài đặt hệ thống; mở trang Hiển thị thay vì xin thêm quyền.
        bright.onTap = { a.closeFlyout(); system(Settings.ACTION_DISPLAY_SETTINGS, "Không mở được cài đặt màn hình") }
        row.addView(bright, LinearLayout.LayoutParams(dp(40), dp(88)).apply { leftMargin = dp(4) })
        return row
    }

    fun notifications(body: LinearLayout, pal: DeskPalette) {
        val list = Ui.column(a).apply { setPadding(dp(16), dp(8), dp(16), dp(16)) }
        if (a.messages.isEmpty()) list.addView(deskText(a, "Không có thông báo mới", 14f, pal.muted)) else a.messages.forEach { list.addView(deskText(a, it, 14f, pal.text).apply { maxLines = 3; setPadding(0, dp(8), 0, dp(8)) }) }
        body.addView(ScrollView(a).apply { addView(list) }, LinearLayout.LayoutParams(-1, -1))
    }
    fun about() { val v = runCatching { a.packageManager.getPackageInfo(a.packageName, 0).versionName }.getOrNull() ?: ""; showText("DroidDesk $v", "Không gian làm việc di động.\nKhông root · Không mạng · Bản cập nhật đi kèm DroidDesk trên máy tính.") }
    fun copyReport() { a.getSystemService(android.content.ClipboardManager::class.java)?.setPrimaryClip(android.content.ClipData.newPlainText("DroidDesk", a.engine.report())); a.note("Đã sao chép thông tin chẩn đoán") }
    fun showText(title: String, message: String) { if (!a.onPhone && a.tell(title, message)) return; AlertDialog.Builder(a).setTitle(title).setMessage(message).setPositiveButton("Đóng", null).show() }

    companion object { const val CONTROLS_W = 176; const val CONTROLS_H = 88 }
}

/** Thanh trượt đứng kiểu macOS: phần đầy dâng từ dưới lên, biểu tượng ở đáy. */
@android.annotation.SuppressLint("ViewConstructor")
internal class LevelPill(c: android.content.Context, private var level: Float, icon: Int, private val pal: DeskPalette) : View(c) {
    var onLevel: ((Float) -> Unit)? = null
    var onTap: (() -> Unit)? = null
    private val p = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG)
    private val image = requireNotNull(c.getDrawable(icon))
    init { isClickable = true; isFocusable = true; setOnClickListener { onTap?.invoke() } }
    override fun onDraw(c: android.graphics.Canvas) {
        // Figma: nền mờ, phần đầy màu trắng dâng từ đáy; cắt theo viên thuốc để đáy không bị vuông.
        val r = width / 2f; val pill = android.graphics.Path().apply { addRoundRect(0f, 0f, width.toFloat(), height.toFloat(), r, r, android.graphics.Path.Direction.CW) }
        c.save(); c.clipPath(pill)
        p.color = pal.ccFill; c.drawRect(0f, height * (1 - level.coerceIn(0f, 1f)), width.toFloat(), height.toFloat(), p); c.restore()
        val w = Ui.dp(context, 18); val h = w * image.intrinsicHeight / image.intrinsicWidth; val x = (width - w) / 2; val y = height - Ui.dp(context, 12) - h
        image.setBounds(x, y, x + w, y + h); image.draw(c)
    }
    override fun performClick(): Boolean = super.performClick()
    @android.annotation.SuppressLint("ClickableViewAccessibility")
    override fun onTouchEvent(e: android.view.MotionEvent): Boolean {
        val change = onLevel ?: return super.onTouchEvent(e)
        if (e.actionMasked == android.view.MotionEvent.ACTION_DOWN || e.actionMasked == android.view.MotionEvent.ACTION_MOVE) { level = (1 - e.y / height.coerceAtLeast(1)).coerceIn(0f, 1f); change(level); invalidate() }
        return true
    }
}
