package com.droiddesk.workspace

import android.graphics.Rect
import android.os.Binder
import android.os.Build
import android.os.Bundle
import android.os.SystemClock
import android.view.Display
import kotlin.concurrent.thread
import kotlin.math.roundToInt

/**
 * Bộ điều khiển cửa sổ DroidDesk. Máy tính chạy lớp này qua ADB:
 *   adb shell CLASSPATH=<apk> app_process /system/bin com.droiddesk.workspace.WmHelper <uid ứng dụng>
 * Nó chạy với quyền "shell" (giống lệnh "am task resize"), nên di chuyển / đổi cỡ / thu nhỏ / đóng được
 * cửa sổ ứng dụng trên màn hình Desktop, thứ mà ứng dụng thường không làm được.
 *
 * Kênh lệnh: WmHelper HỎI DroidDesk qua ContentProvider (wmTake / wmReply), không mở socket.
 * Trên điện thoại thật SELinux chặn ứng dụng nối socket tới tiến trình shell; đường "content call" thì được phép.
 *
 * An toàn:
 *  - chỉ nói chuyện với provider của đúng gói com.droiddesk.workspace (kiểm tra gói sở hữu provider);
 *  - chỉ thao tác cửa sổ trên màn hình phụ (không bao giờ màn hình điện thoại), và chỉ cửa sổ đang có trên màn hình đó;
 *  - tự thoát khi máy tính ngắt (stdin đóng).
 *
 * Giao thức: mỗi lệnh một dòng, trả về một hoặc nhiều dòng, kết thúc bằng "ok" hoặc "err <lý do>".
 *   list <display>                        -> "task <id> <l> <t> <r> <b> <mode> <visible> <package>" ... "ok"
 *   move <display> <id> <l> <t> <r> <b>   focus <display> <id>   close <display> <id>   min <display> <id>
 * Toạ độ trong giao thức là kích thước NHÌN THẤY (đã tính hệ số MIUI thu nhỏ cửa sổ freeform).
 */
object WmHelper {
    const val AUTHORITY = "com.droiddesk.workspace.catalog"
    const val PACKAGE = "com.droiddesk.workspace"
    private const val RESIZE_MODE_USER = 1
    private const val WINDOWING_MODE_FREEFORM = 5

    /** Ghi nhật ký ra stdout; máy tính lưu vào %LOCALAPPDATA%\DroidDesk\logs\wm-helper.log. */
    private fun log(msg: String) { println("${SystemClock.uptimeMillis() % 100_000_000} $msg"); System.out.flush() }

    /**
     * Giữ điện thoại không tự khóa khi Desktop đang chạy: Android ẩn mọi thanh tiêu đề (cửa sổ nổi) sau màn hình khóa.
     * Khóa thức của ứng dụng và --keep-active của scrcpy chỉ giữ màn hình ảo; màn hình điện thoại là nhóm riêng và vẫn hết giờ.
     * Chỉ báo "đang có người dùng" cho màn hình 0: không đánh thức máy đã khóa, không đổi cài đặt, tự dừng khi phiên đóng.
     */
    private fun keepPhoneAwake() = Thread {
        val power = runCatching {
            val b = Class.forName("android.os.ServiceManager").getMethod("getService", String::class.java).invoke(null, "power") as android.os.IBinder
            Class.forName("android.os.IPowerManager\$Stub").getMethod("asInterface", android.os.IBinder::class.java).invoke(null, b)!!
        }.getOrNull() ?: return@Thread
        val poke = power.javaClass.methods.filter { it.name == "userActivity" }.maxByOrNull { it.parameterTypes.size } ?: return@Thread
        var said = false
        while (true) {
            val now = android.os.SystemClock.uptimeMillis()
            val r = runCatching { if (poke.parameterTypes.size == 4) poke.invoke(power, Display.DEFAULT_DISPLAY, now, 0, 0) else poke.invoke(power, now, 0, 0) }
            if (!said) { said = true; log("keep awake: " + (r.exceptionOrNull()?.let { (it.cause ?: it).toString() } ?: "ok")) }
            if (r.isFailure) return@Thread
            Thread.sleep(5_000)
        }
    }.apply { isDaemon = true; start() }

    @JvmStatic
    fun main(args: Array<String>) {
        val allowed = args.firstOrNull()?.toIntOrNull()
        if (allowed == null || allowed < 10000) { System.err.println("usage: WmHelper <app uid>"); System.exit(2) }
        // Máy tính ngắt ADB -> stdin đóng -> thoát, không để tiến trình mồ côi.
        thread(isDaemon = true, name = "stdin") {
            try { while (System.`in`.read() >= 0) Unit } catch (_: Exception) {}
            System.exit(0)
        }
        log("start sdk=${Build.VERSION.SDK_INT} ${Build.MANUFACTURER} ${Build.MODEL}")
        println("ready"); System.out.flush()
        keepPhoneAwake()
        val tasks = try { Tasks() } catch (e: Throwable) { log("atm failed: $e"); System.exit(4); return }
        var firstOk = false
        while (true) {
            var provider: Provider? = null
            try {
                provider = Provider(AUTHORITY, PACKAGE)
                log("provider connected")
                while (true) {
                    val job = provider.call("wmTake", null, null) ?: continue
                    val line = job.getString("cmd") ?: continue
                    val id = job.getLong("id")
                    val reply = if (line.length > 200) "err long" else runCatching { tasks.handle(line.trim().split(' ').filter { it.isNotEmpty() }) }
                        .getOrElse { log("cmd '$line' failed: ${it.cause ?: it}"); "err " + (it.cause ?: it).javaClass.simpleName }
                    if (!firstOk && !reply.startsWith("err")) { firstOk = true; log("first command ok: '$line' -> ${reply.lineSequence().last()}") }
                    else if (reply.startsWith("err") && !line.startsWith("list")) log("cmd '$line' -> $reply")
                    provider.call("wmReply", id.toString(), Bundle().apply { putString("out", reply) })
                }
            } catch (e: Throwable) {
                log("provider error: ${e.cause ?: e}")
                runCatching { provider?.release() }
                Thread.sleep(1_000)
            }
        }
    }

    /**
     * Gọi ContentProvider của DroidDesk từ tiến trình shell, giống lệnh "content call"
     * (IActivityManager.getContentProviderExternal + IContentProvider.call). API ẩn, gọi bằng phản chiếu.
     */
    class Provider(private val authority: String, pkg: String) {
        private val am: Any = Class.forName("android.app.ActivityManager").getMethod("getService").invoke(null)!!
        private val token = Binder()
        private val provider: Any

        init {
            val get = am.javaClass.methods.filter { it.name == "getContentProviderExternal" }.minByOrNull { it.parameterTypes.size }
                ?: throw NoSuchMethodException("getContentProviderExternal")
            val holder = when (get.parameterTypes.size) {
                3 -> get.invoke(am, authority, 0, token)
                else -> get.invoke(am, authority, 0, token, "droiddesk-wm")
            } ?: throw IllegalStateException("DroidDesk provider not found")
            val info = field(holder, "info") as? android.content.pm.ProviderInfo
            if (info?.packageName != pkg) throw SecurityException("provider belongs to ${info?.packageName}")
            provider = field(holder, "provider") ?: throw IllegalStateException("no provider binder")
        }

        fun call(method: String, arg: String?, extras: Bundle?): Bundle? {
            val m = provider.javaClass.methods.filter { it.name == "call" }
            return if (Build.VERSION.SDK_INT >= 31) {
                val source = android.content.AttributionSource.Builder(2000).setPackageName("com.android.shell").build()
                val f = m.first { it.parameterTypes.size == 5 && it.parameterTypes[0] == android.content.AttributionSource::class.java }
                f.invoke(provider, source, authority, method, arg, extras) as Bundle?
            } else {
                val f6 = m.firstOrNull { it.parameterTypes.size == 6 }
                if (f6 != null) f6.invoke(provider, "com.android.shell", null, authority, method, arg, extras) as Bundle?
                else m.first { it.parameterTypes.size == 5 }.invoke(provider, "com.android.shell", authority, method, arg, extras) as Bundle?
            }
        }

        fun release() {
            val r = am.javaClass.methods.firstOrNull { it.name == "removeContentProviderExternal" && it.parameterTypes.size == 2 } ?: return
            r.invoke(am, authority, token)
        }
    }

    /** Lớp mỏng quanh IActivityTaskManager (API ẩn, gọi bằng phản chiếu; cùng các hàm mà lệnh "am" dùng). */
    class Tasks {
        private val atm: Any = Class.forName("android.app.ActivityTaskManager").getMethod("getService").invoke(null)!!

        fun handle(a: List<String>): String {
            val cmd = a.getOrNull(0) ?: return "err empty"
            val display = a.getOrNull(1)?.toIntOrNull() ?: return "err display"
            if (display == Display.DEFAULT_DISPLAY || display < 0) return "err display"
            val quick = if (cmd == "move") a.getOrNull(2)?.toIntOrNull()?.let { known[it] }?.takeIf { it.first == display }?.second else null
            val all = if (quick != null) listOf(quick) else list(display)
            // Báo kích thước THẬT trên màn hình (MIUI thu nhỏ cửa sổ freeform), để thanh tiêu đề khớp với cửa sổ.
            if (cmd == "list") return all.joinToString("") {
                val v = FreeformScale.visual(it.bounds.left, it.bounds.top, it.bounds.right, it.bounds.bottom, it.scale)
                "task ${it.id} ${v[0]} ${v[1]} ${v[2]} ${v[3]} ${it.mode} ${if (it.visible) 1 else 0} ${it.pkg} ${it.corner.roundToInt()}\n"
            } + "ok"
            val id = a.getOrNull(2)?.toIntOrNull() ?: return "err id"
            val task = all.firstOrNull { it.id == id } ?: return "err gone"
            when (cmd) {
                "move" -> {
                    val n = a.drop(3).map { it.toIntOrNull() ?: return "err rect" }
                    if (n.size != 4) return "err rect"
                    // Ứng dụng gửi kích thước nhìn thấy -> đổi về kích thước Android dùng.
                    val l = FreeformScale.logical(n[0], n[1], n[2], n[3], task.scale, task.bounds.width(), task.bounds.height())
                    val r = Rect(l[0], l[1], l[2], l[3])
                    if (r.width() < 120 || r.height() < 120 || r.width() > 16384 || r.height() > 16384) return "err rect"
                    call("resizeTask", id, r, RESIZE_MODE_USER)
                    known[id] = display to task.copy(bounds = r)
                }
                "tuck" -> tuck(task)
                "focus" -> call("setFocusedTask", id)
                "close" -> call("removeTask", id)
                "min" -> if (miuiFreeform != null) return "err unsupported" else lower(task)
                else -> return "err command"
            }
            return "ok"
        }

        /**
         * Báo cho ứng dụng: phía trên có thanh tiêu đề cao bằng phần MIUI bo góc, nội dung hãy chừa ra. Nhờ vậy phần bo nấp được sau
         * thanh tiêu đề DroidDesk. Đây là khoảng chừa "caption bar" chuẩn của Android cho cửa sổ tự do, tự mất khi cửa sổ đóng;
         * Android tính nó theo chiều cao, không theo vị trí, nên kéo cửa sổ không phải báo lại.
         */
        private fun tuck(task: Info) {
            if (task.corner <= 0f) throw IllegalStateException("no corner")
            val type = Class.forName("android.view.InsetsState").getField("ITYPE_CAPTION_BAR").getInt(null)
            val wct = Class.forName("android.window.WindowContainerTransaction").getConstructor().newInstance()
            val height = kotlin.math.ceil(task.corner / task.scale).toInt(); val b = task.bounds
            wct.javaClass.getMethod("addRectInsetsProvider", Class.forName("android.window.WindowContainerToken"), Rect::class.java, IntArray::class.java)
                .invoke(wct, task.token ?: throw IllegalStateException("no token"), Rect(b.left, b.top, b.right, b.top + height), intArrayOf(type))
            val organizer = atm.javaClass.getMethod("getWindowOrganizerController").invoke(atm)!!
            organizer.javaClass.getMethod("applyTransaction", wct.javaClass).invoke(organizer, wct)
        }

        data class Info(val id: Int, val bounds: Rect, val mode: Int, val visible: Boolean, val pkg: String, val token: Any?, val scale: Float = 1f, val corner: Float = 0f)

        /** Dịch vụ cửa sổ nhỏ của MIUI (miui.app.IMiuiFreeFormManager); máy khác không có -> null. */
        private val miuiFreeform: Any? by lazy {
            runCatching {
                val b = atm.javaClass.getMethod("getMiuiFreeFormManagerService").invoke(atm) as android.os.IBinder
                Class.forName("miui.app.IMiuiFreeFormManager\$Stub").getMethod("asInterface", android.os.IBinder::class.java).invoke(null, b)
            }.getOrNull()
        }

        /** MIUI vẽ cửa sổ freeform thu nhỏ (freeFormScale) và bo góc (freeformCornerRadius: điểm ảnh nhìn thấy, đo trên SurfaceFlinger = 50, KHÔNG nhân scale). Máy khác: (1, 0). */
        private fun miuiLook(taskId: Int): Pair<Float, Float> {
            val svc = miuiFreeform ?: return 1f to 0f
            return runCatching {
                val info = svc.javaClass.getMethod("getFreeFormStackInfoByStackId", Int::class.javaPrimitiveType).invoke(svc, taskId)!!
                val corner = (field(info, "freeformCornerRadius") as? Float)?.takeIf { it in 0f..200f } ?: 0f
                FreeformScale.sane(field(info, "freeFormScale") as? Float) to corner
            }.getOrDefault(1f to 0f)
        }

        fun list(display: Int): List<Info> {
            val raw = runCatching { call("getAllRootTaskInfosOnDisplay", display) }.recoverCatching { call("getAllStackInfosOnDisplay", display) }.getOrThrow() as List<*>
            return raw.mapNotNull { info ->
                info ?: return@mapNotNull null
                val id = (field(info, "taskId") as? Int)?.takeIf { it > 0 } ?: (field(info, "taskIds") as? IntArray)?.lastOrNull() ?: return@mapNotNull null
                val bounds = field(info, "bounds") as? Rect ?: return@mapNotNull null
                val cfg = field(info, "configuration")
                val mode = runCatching { val wc = cfg!!.javaClass.getField("windowConfiguration").get(cfg); wc.javaClass.getMethod("getWindowingMode").invoke(wc) as Int }.getOrDefault(0)
                val top = (field(info, "topActivity") ?: field(info, "baseActivity")) as? android.content.ComponentName
                val (scale, corner) = if (mode == WINDOWING_MODE_FREEFORM) miuiLook(id) else 1f to 0f
                Info(id, Rect(bounds), mode, field(info, "visible") as? Boolean ?: true, top?.packageName ?: "-", field(info, "token"), scale, corner)
            }.also { found -> known.clear(); found.forEach { known[it.id] = display to it } }
        }

        /**
         * Thu nhỏ = đưa cửa sổ xuống dưới Desktop. MIUI giữ cửa sổ tự do luôn trên cùng nên không làm được: báo không hỗ trợ.
         * KHÔNG dùng WindowContainerTransaction.setHidden: đó là trạng thái riêng của SystemUI, đổi từ ngoài có thể làm SystemUI sập.
         */
        private fun lower(task: Info) {
            val token = task.token ?: throw IllegalStateException("no token")
            val wct = Class.forName("android.window.WindowContainerTransaction").getConstructor().newInstance()
            wct.javaClass.getMethod("reorder", Class.forName("android.window.WindowContainerToken"), Boolean::class.javaPrimitiveType).invoke(wct, token, false)
            val organizer = atm.javaClass.getMethod("getWindowOrganizerController").invoke(atm)!!
            organizer.javaClass.getMethod("applyTransaction", wct.javaClass).invoke(organizer, wct)
        }

        /** Cửa sổ biết được từ lần "list" gần nhất: kéo cửa sổ gửi hàng chục lệnh mỗi giây, không hỏi lại cả danh sách từng lần. */
        private val known = HashMap<Int, Pair<Int, Info>>()
        private val methods = HashMap<String, java.lang.reflect.Method>()

        private fun call(name: String, vararg args: Any): Any? {
            val m = methods.getOrPut("$name/${args.size}") { atm.javaClass.methods.firstOrNull { it.name == name && it.parameterTypes.size == args.size } ?: throw NoSuchMethodException(name) }
            return m.invoke(atm, *args)
        }
    }

    internal fun field(o: Any, name: String): Any? {
        var c: Class<*>? = o.javaClass
        while (c != null) {
            runCatching { return c!!.getDeclaredField(name).apply { isAccessible = true }.get(o) }
            c = c.superclass
        }
        return null
    }
}
