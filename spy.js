(function() {
    // 1. Cấu hình
    const SERVER_URL = "http://" + window.location.hostname + ":5000/api/report";
    const PASTE_THRESHOLD = 50; // Cảnh báo nếu paste trên 50 ký tự

    // Lấy tên đội (lấy từ Title hoặc URL)
    const TEAM_NAME = document.title.split(' ')[0] || "Unknown Team";

    function sendReport(action, details) {
        // Dùng Beacon API để gửi tin ngầm (nhanh hơn fetch)
        const data = JSON.stringify({
            team: TEAM_NAME,
            action: action,
            details: details
        });
        
        // Fallback dùng fetch nếu cần
        fetch(SERVER_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: data
        }).catch(e => console.error("Monitor error:", e));
    }

    // 2. BẮT SỰ KIỆN RỜI TAB (Visibility Change)
    document.addEventListener("visibilitychange", function() {
        if (document.hidden) {
            window.lastBlurTime = Date.now();
        } else {
            if (window.lastBlurTime) {
                const duration = Math.round((Date.now() - window.lastBlurTime) / 1000);
                if (duration > 2) { // Chỉ báo nếu rời đi > 2 giây
                    sendReport("TAB_SWITCH", duration);
                    console.log(`[Spy] Rời tab ${duration}s`);
                }
                window.lastBlurTime = 0;
            }
        }
    });

    // 3. BẮT SỰ KIỆN PASTE (QUAN TRỌNG: Dùng Capture Phase = true)
    // Tham số 'true' ở cuối là chìa khóa để bắt sự kiện TRƯỚC khi VS Code xử lý
    window.addEventListener("paste", function(e) {
        try {
            // Lấy dữ liệu clipboard
            const clipboardData = e.clipboardData || window.clipboardData;
            const pastedData = clipboardData.getData('text');

            console.log(`[Spy] Detected paste length: ${pastedData.length}`);

            if (pastedData.length > PASTE_THRESHOLD) {
                sendReport("PASTE", pastedData.length);
                
                // (Tùy chọn) Chặn luôn không cho paste nếu muốn gắt:
                // e.preventDefault();
                // e.stopPropagation();
                // alert("Cấm paste code dài! Hãy tự gõ.");
            }
        } catch (err) {
            console.error("[Spy] Paste error:", err);
        }
    }, true); // <--- TRUE: Bắt buộc phải có để hoạt động trong VS Code

    console.log("🛡️ Spy Script V2 Loaded (Capture Mode)");

})();