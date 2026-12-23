package com.droiddesk.workspace

import android.graphics.Rect
import android.net.LocalServerSocket
import android.net.LocalSocket
import android.view.Display
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.PrintWriter
import kotlin.concurrent.thread

/**
 * Bộ điều khiển cửa sổ DroidDesk. Máy tính chạy lớp này qua ADB:
 *   adb shell CLASSPATH=<apk> app_process /system/bin com.droiddesk.workspace.WmHelper <uid ứng dụng>
 * Nó chạy với quyền "shell" (giống lệnh "am task resize"), nên di chuyển / thu nhỏ / đóng được
 * cửa sổ ứng dụng trên màn hình Desktop, thứ mà ứng dụng thường không làm được.
 *
 * An toàn:
 *  - chỉ nhận kết nối từ đúng uid của ứng dụng DroidDesk (kiểm tra bằng thông tin tiến trình của socket);
 *  - chỉ thao tác cửa sổ trên màn hình phụ (không bao giờ màn hình điện thoại), và chỉ cửa sổ đang có trên màn hình đó;
 *  - tự thoát khi máy tính ngắt (stdin đóng).
 *
 * Giao thức: mỗi dòng một lệnh, trả về một hoặc nhiều dòng, kết thúc bằng "ok" hoặc "err <lý do>".
 *   list <display>                        -> "task <id> <l> <t> <r> <b> <mode> <visible> <package>" ... "ok"
 *   move <display> <id> <l> <t> <r> <b>   focus <display> <id>   close <display> <id>   min <display> <id>
 */
object WmHelper {
    const val SOCKET = "droiddesk.wm"
    private const val RESIZE_MODE_USER = 1

    @JvmStatic
    fun main(args: Array<String>) {
        val allowed = args.firstOrNull()?.toIntOrNull()
        if (allowed == null || allowed < 10000) { System.err.println("usage: WmHelper <app uid>"); System.exit(2) }
        val server = try { LocalServerSocket(SOCKET) } catch (e: Exception) { System.err.println("busy: ${e.message}"); System.exit(3); return }
        // Máy tính ngắt ADB -> stdin đóng -> thoát, không để tiến trình mồ côi.
        thread(isDaemon = true, name = "stdin") {
            try { while (System.`in`.read() >= 0) Unit } catch (_: Exception) {}
            System.exit(0)
        }
        println("ready"); System.out.flush()
        val tasks = Tasks()
        while (true) {
            val client = try { server.accept() } catch (_: Exception) { continue }
            thread(isDaemon = true, name = "client") { serve(client, allowed!!, tasks) }
        }
    }

    private fun serve(socket: LocalSocket, allowed: Int, tasks: Tasks) = socket.use { s ->
        val uid = runCatching { s.peerCredentials.uid }.getOrDefault(-1)
        val out = PrintWriter(s.outputStream, true)
        if (uid != allowed) { out.println("err denied"); return }
        val input = BufferedReader(InputStreamReader(s.inputStream), 4096)
        while (true) {
            val line = input.readLine() ?: return
            if (line.length > 200) { out.println("err long"); continue }
            val reply = runCatching { tasks.handle(line.trim().split(' ').filter { it.isNotEmpty() }) }
                .getOrElse { "err " + (it.cause ?: it).javaClass.simpleName }
            out.println(reply)
        }
    }

    /** Lớp mỏng quanh IActivityTaskManager (API ẩn, gọi bằng phản chiếu; cùng các hàm mà lệnh "am" dùng). */
    class Tasks {
        private val atm: Any = Class.forName("android.app.ActivityTaskManager").getMethod("getService").invoke(null)!!

        fun handle(a: List<String>): String {
            val cmd = a.getOrNull(0) ?: return "err empty"
            val display = a.getOrNull(1)?.toIntOrNull() ?: return "err display"
            if (display == Display.DEFAULT_DISPLAY || display < 0) return "err display"
            val all = list(display)
            if (cmd == "list") return all.joinToString("") { "task ${it.id} ${it.bounds.left} ${it.bounds.top} ${it.bounds.right} ${it.bounds.bottom} ${it.mode} ${if (it.visible) 1 else 0} ${it.pkg}\n" } + "ok"
            val id = a.getOrNull(2)?.toIntOrNull() ?: return "err id"
            val task = all.firstOrNull { it.id == id } ?: return "err gone"
            when (cmd) {
                "move" -> {
                    val n = a.drop(3).map { it.toIntOrNull() ?: return "err rect" }
                    if (n.size != 4) return "err rect"
                    val r = Rect(n[0], n[1], n[2], n[3])
                    if (r.width() < 120 || r.height() < 120 || r.width() > 16384 || r.height() > 16384) return "err rect"
                    call("resizeTask", id, r, RESIZE_MODE_USER)
                }
                "focus" -> call("setFocusedTask", id)
                "close" -> call("removeTask", id)
                "min" -> minimize(task)
                else -> return "err command"
            }
            return "ok"
        }

        data class Info(val id: Int, val bounds: Rect, val mode: Int, val visible: Boolean, val pkg: String, val token: Any?)

        fun list(display: Int): List<Info> {
            val raw = runCatching { call("getAllRootTaskInfosOnDisplay", display) }.recoverCatching { call("getAllStackInfosOnDisplay", display) }.getOrThrow() as List<*>
            return raw.mapNotNull { info ->
                info ?: return@mapNotNull null
                val id = (field(info, "taskId") as? Int)?.takeIf { it > 0 } ?: (field(info, "taskIds") as? IntArray)?.lastOrNull() ?: return@mapNotNull null
                val bounds = field(info, "bounds") as? Rect ?: return@mapNotNull null
                val cfg = field(info, "configuration")
                val mode = runCatching { val wc = cfg!!.javaClass.getField("windowConfiguration").get(cfg); wc.javaClass.getMethod("getWindowingMode").invoke(wc) as Int }.getOrDefault(0)
                val top = (field(info, "topActivity") ?: field(info, "baseActivity")) as? android.content.ComponentName
                Info(id, Rect(bounds), mode, field(info, "visible") as? Boolean ?: true, top?.packageName ?: "-", field(info, "token"))
            }
        }

        /** Thu nhỏ = đưa cửa sổ xuống dưới Desktop (WindowContainerTransaction.reorder). */
        private fun minimize(task: Info) {
            val token = task.token ?: throw IllegalStateException("no token")
            val wct = Class.forName("android.window.WindowContainerTransaction").getConstructor().newInstance()
            wct.javaClass.getMethod("reorder", Class.forName("android.window.WindowContainerToken"), Boolean::class.javaPrimitiveType).invoke(wct, token, false)
            val organizer = atm.javaClass.getMethod("getWindowOrganizerController").invoke(atm)!!
            organizer.javaClass.getMethod("applyTransaction", wct.javaClass).invoke(organizer, wct)
        }

        private fun call(name: String, vararg args: Any): Any? {
            val m = atm.javaClass.methods.firstOrNull { it.name == name && it.parameterTypes.size == args.size } ?: throw NoSuchMethodException(name)
            return m.invoke(atm, *args)
        }

        private fun field(o: Any, name: String): Any? {
            var c: Class<*>? = o.javaClass
            while (c != null) {
                runCatching { return c!!.getDeclaredField(name).apply { isAccessible = true }.get(o) }
                c = c.superclass
            }
            return null
        }
    }
}
