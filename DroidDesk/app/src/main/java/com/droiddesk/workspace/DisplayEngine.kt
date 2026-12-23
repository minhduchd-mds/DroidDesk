package com.droiddesk.workspace

import android.app.ActivityManager
import android.app.ActivityOptions
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.hardware.display.DisplayManager
import android.hardware.usb.UsbManager
import android.view.Display
import android.os.Build

/**
 * Màn hình ảo do DroidDesk Engine dựng cho máy tính. Từ 0.23.7 máy chủ đặt tên "DroidDesk";
 * vẫn nhận "scrcpy" của bản máy tính cũ hoặc scrcpy chính thức.
 */
internal fun isEngineDisplay(name: String?) = name != null && (name.equals("DroidDesk", true) || name.equals("scrcpy", true))


internal data class Screen(val id:Int,val name:String,val width:Int,val height:Int,val hz:Float,val presentation:Boolean,val privateDisplay:Boolean,val state:Int)
internal sealed class LaunchResult {
    object Started : LaunchResult()
    data class Blocked(val reason:String) : LaunchResult()
}
internal class DisplayEngine(private val context:Context) {
    val manager = requireNotNull(context.getSystemService(DisplayManager::class.java))
    private val activityManager = requireNotNull(context.getSystemService(ActivityManager::class.java))
    val supportsSecondary get() = context.packageManager.hasSystemFeature(PackageManager.FEATURE_ACTIVITIES_ON_SECONDARY_DISPLAYS)
    val supportsFreeform get() = context.packageManager.hasSystemFeature(PackageManager.FEATURE_FREEFORM_WINDOW_MANAGEMENT)
    val supportsUsb get() = context.packageManager.hasSystemFeature(PackageManager.FEATURE_USB_HOST)
    fun screens():List<Screen> {
        val presentation=manager.getDisplays(DisplayManager.DISPLAY_CATEGORY_PRESENTATION)
        val ids=presentation.map{it.displayId}.toSet()
        return (manager.displays.toList()+presentation.toList()).distinctBy{it.displayId}.filter{it.isValid && it.displayId!=Display.DEFAULT_DISPLAY}.map {
            Screen(it.displayId,it.name,it.mode.physicalWidth,it.mode.physicalHeight,it.mode.refreshRate,it.displayId in ids,(it.flags and Display.FLAG_PRIVATE)!=0,it.state)
        }
    }
    fun usbDevices():List<String> = runCatching {
        context.getSystemService(UsbManager::class.java)?.deviceList?.values?.map { d ->
            val product=runCatching{d.productName}.getOrNull() ?: "Thiết bị USB"
            "$product · VID:PID %04X:%04X · class %02X".format(d.vendorId,d.productId,d.deviceClass)
        }?.sorted() ?: emptyList()
    }.getOrDefault(emptyList())
    fun report():String = buildString {
        appendLine("DroidDesk 0.10.0 — chẩn đoán cục bộ")
        appendLine("${Build.MANUFACTURER} ${Build.MODEL} · Android ${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})")
        appendLine("USB host feature: $supportsUsb; secondary activities feature: $supportsSecondary; freeform feature: $supportsFreeform")
        val visibleScreens=screens()
        val connection=ValidationRules.connection(usbDevices().size,visibleScreens.map { DisplayEvidence(it.id,!it.privateDisplay && it.state==Display.STATE_ON) })
        appendLine("Connection evidence: $connection")
        appendLine("Màn hình phụ Android: ${visibleScreens.size}")
        val input = context.getSystemService(android.hardware.input.InputManager::class.java)
        val devices = input?.let { mgr -> mgr.inputDeviceIds.toList().mapNotNull { id -> mgr.getInputDevice(id) } }.orEmpty().filter { !it.isVirtual }
        appendLine("Thiết bị nhập vật lý Android: ${devices.size}; mouse=${devices.count{it.supportsSource(android.view.InputDevice.SOURCE_MOUSE)}}; keyboard=${devices.count{it.keyboardType==android.view.InputDevice.KEYBOARD_TYPE_ALPHABETIC}}")
        screens().forEach{appendLine("ID ${it.id}: ${it.name} ${it.width}x${it.height} ${it.hz} Hz; presentation=${it.presentation}; private=${it.privateDisplay}; state=${it.state}")}
        appendLine("USB devices:"); usbDevices().forEach{appendLine(it)}
        appendLine("USB enumeration không xác nhận DP Alt Mode/HDMI. Không đọc serial hoặc dữ liệu USB.")
        append(ValidationStore.report())
    }
    fun screenDetails(id:Int):String {
        val d=manager.getDisplay(id) ?: return "Màn hình đã ngắt kết nối."
        return buildString {
            appendLine("Display ID: $id · state: ${d.state}")
            appendLine("Mode: ${d.mode.physicalWidth} × ${d.mode.physicalHeight} · ${d.mode.refreshRate} Hz")
            @Suppress("DEPRECATION")
            val metrics=android.util.DisplayMetrics().also { d.getRealMetrics(it) }
            appendLine("Density: ${metrics.densityDpi} dpi")
            appendLine("Modes reported by Android:")
            d.supportedModes.take(24).forEach { appendLine("  ${it.physicalWidth} × ${it.physicalHeight} · ${it.refreshRate} Hz") }
            appendLine("Read-only capability report; not proof of physical HDMI transport.")
        }
    }
    fun launch(intent:Intent,id:Int,preset:WindowPreset=WindowPreset.SYSTEM,bounds:android.graphics.Rect?=null,windowed:Boolean=false):LaunchResult {
        val target=manager.getDisplay(id)
        if(target==null || !target.isValid) return LaunchResult.Blocked("Màn hình không còn kết nối.")
        if(id!=Display.DEFAULT_DISPLAY && target.state!=Display.STATE_ON) return LaunchResult.Blocked("Màn hình chưa bật (state ${target.state}).")
        // Feature flag is advisory; per-intent platform policy decides. Never bypass it.
        return try {
            if(id!=Display.DEFAULT_DISPLAY && !activityManager.isActivityStartAllowedOnDisplay(context,id,intent)) return LaunchResult.Blocked("Android chặn Activity trên màn hình này. Thử chế độ trình chiếu nếu được hỗ trợ.")
            val options=ActivityOptions.makeBasic().setLaunchDisplayId(id)
            // Public hint only. The OS decides actual windowing mode and placement.
            if((supportsFreeform || windowed) && (bounds != null || preset != WindowPreset.SYSTEM)) {
                @Suppress("DEPRECATION")
                val metrics = android.util.DisplayMetrics().also { target.getRealMetrics(it) }
                (bounds ?: preset.bounds(metrics.widthPixels,metrics.heightPixels))?.let { options.setLaunchBounds(it) }
            }
            val bundle=options.toBundle()
            // Cửa sổ tự do (freeform) khi người dùng đã bật trong Tùy chọn nhà phát triển. Khoá công khai của ActivityOptions.
            if(windowed) bundle.putInt("android.activity.windowingMode",5)
            context.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),bundle)
            LaunchResult.Started
        } catch(e:RuntimeException){LaunchResult.Blocked("Không mở được: ${e.javaClass.simpleName}")}
    }
}
