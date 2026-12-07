"""v0.10: prevent secondary-display document picker takeover."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
src="app/src/main/java/com/droiddesk/workspace/"
def replace(file,old,new):
    p=root/file
    s=p.read_text(encoding="utf-8")
    if s.count(old)!=1: raise SystemExit("Expected one anchor: "+file+" "+old[:100])
    p.write_text(s.replace(old,new,1),encoding="utf-8")
replace("app/build.gradle.kts",'versionCode = 9\n        versionName = "0.9.0"','versionCode = 10\n        versionName = "0.10.0"')
replace(src+"MainActivity.kt",'DROIDDESK  /  0.9  ·  WINDOWS','DROIDDESK  /  0.10  ·  SAFE WORKSPACE')
replace(src+"DisplayEngine.kt",'DroidDesk 0.9.0 — chẩn đoán cục bộ','DroidDesk 0.10.0 — chẩn đoán cục bộ')
f=src+"DesktopActivity.kt"
replace(f,'val normalW=min(dp(690),canvas.width); val normalH=min(dp(460),canvas.height)','''val bounded=key=="Tệp" || key=="Xem tệp"
        val maxW=if(bounded) max(1,(canvas.width*0.82).toInt()) else canvas.width
        val maxH=if(bounded) max(1,(canvas.height*0.80).toInt()) else canvas.height
        val normalW=min(dp(690),maxW); val normalH=min(dp(460),maxH)''')
replace(f,'control("+","Phóng to hoặc khôi phục",0xff39c96b.toInt()) {','if(!bounded) control("+","Phóng to hoặc khôi phục",0xff39c96b.toInt()) {')
replace(f,'coerceIn(min(dp(280),canvas.width),canvas.width);lp.height=(originH+(event.rawY-originY).toInt()).coerceIn(min(dp(200),canvas.height),canvas.height)','coerceIn(min(dp(280),maxW),maxW);lp.height=(originH+(event.rawY-originY).toInt()).coerceIn(min(dp(200),maxH),maxH)')
replace(f,'val w = if (lp.width < 0) canvas.width else min(lp.width,canvas.width)\n        val h = if (lp.height < 0) canvas.height else min(lp.height,canvas.height)','''val bounded=panels["Tệp"]===panel || panels["Xem tệp"]===panel
        val maxW=if(bounded) max(1,(canvas.width*0.82).toInt()) else canvas.width
        val maxH=if(bounded) max(1,(canvas.height*0.80).toInt()) else canvas.height
        val w = if (lp.width < 0) maxW else min(lp.width,maxW)
        val h = if (lp.height < 0) maxH else min(lp.height,maxH)''')
replace(f,'    private fun openFiles() {\n        val content=padColumn(); content.addView(Ui.label(this,"Mở tệp văn bản bằng bộ chọn tệp Android. Không yêu cầu quyền đọc toàn bộ bộ nhớ.",15f)); content.addView(Ui.button(this,"Chọn tệp văn bản") { try { startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("text/*"),1001) } catch(e:RuntimeException) { notice("Không tìm thấy bộ chọn tệp.") } }); openPanel("Tệp","Tệp cục bộ",content)\n    }','''    private fun openFiles() {
        val content=padColumn()
        if(requestedDisplay!=Display.DEFAULT_DISPLAY) {
            content.addView(Ui.label(this,"Tệp · Cửa sổ an toàn",18f,Ui.text,true))
            content.addView(Ui.label(this,"Duyệt thư mục bằng Native Desktop trên PC. Không mở bộ chọn Android toàn màn hình trên màn hình phụ.",14f,Ui.muted))
            content.addView(Ui.button(this,"Mở Tệp trên PC") {
                val sent=runCatching {
                    val marker=java.io.File(filesDir,"pc-window-session")
                    val token=marker.readText().trim()
                    val age=System.currentTimeMillis()-marker.lastModified()
                    require(token.matches(Regex("[a-f0-9]{32}")) && age in 0L..20_000L)
                    require(java.io.File(filesDir,"pc-files-capability").readText().trim()==token)
                    val queue=java.io.File(filesDir,"pc-window-requests")
                    require(queue.length()<48_000L)
                    queue.appendText("$token|"+java.util.UUID.randomUUID()+"|com.droiddesk.files\\n")
                }.isSuccess
                notice(if(sent) "Đã gửi yêu cầu mở Tệp trên PC." else "Mở Tệp từ PC Connect v0.6 trở lên.")
            })
        } else {
            content.addView(Ui.button(this,"Chọn tệp văn bản") {
                try { startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("text/*"),1001) }
                catch(e:RuntimeException) { notice("Không tìm thấy bộ chọn tệp.") }
            })
        }
        content.addView(Ui.button(this,"Đóng · Về Desktop"){panels.remove("Tệp")?.let{canvas.removeView(it)};updateCount()})
        openPanel("Tệp","Tệp cục bộ",content)
    }
    @Deprecated("Legacy Back API")
    override fun onBackPressed() {
        if(!::canvas.isInitialized){finish();return}
        val top=(canvas.childCount-1 downTo 0).map{canvas.getChildAt(it)}.firstOrNull{v->v.visibility==View.VISIBLE && panels.values.any{it===v}}
        val entry=panels.entries.firstOrNull{it.value===top}
        if(entry!=null){canvas.removeView(entry.value);panels.remove(entry.key);updateCount()}
        else notice("Đang ở Desktop · dùng nút Thoát desktop nếu muốn đóng phiên.")
    }''')
print("v0.10 safe workspace patch applied")
