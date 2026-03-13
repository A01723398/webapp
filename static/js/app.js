document.addEventListener("DOMContentLoaded", () => {
    const animated = document.querySelectorAll(".reveal-up");
    animated.forEach((el, index) => {
        el.style.animationDelay = `${index * 70}ms`;
        el.classList.add("revealed");
    });

    const startCameraBtn = document.getElementById("start-camera-btn");
    const captureBtn = document.getElementById("capture-qr-btn");
    const video = document.getElementById("qr-video");
    const canvas = document.getElementById("qr-canvas");
    const hiddenInput = document.getElementById("webcam_image");

    let mediaStream = null;

    if (startCameraBtn && video) {
        startCameraBtn.addEventListener("click", async () => {
            try {
                mediaStream = await navigator.mediaDevices.getUserMedia({
                    video: { facingMode: "environment" },
                    audio: false
                });
                video.srcObject = mediaStream;
            } catch (error) {
                alert("No se pudo acceder a la webcam.");
                console.error(error);
            }
        });
    }

    if (captureBtn && video && canvas && hiddenInput) {
        captureBtn.addEventListener("click", () => {
            if (!video.videoWidth || !video.videoHeight) {
                alert("Primero activa la webcam.");
                return;
            }

            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;

            const ctx = canvas.getContext("2d");
            ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

            const dataUrl = canvas.toDataURL("image/png");
            hiddenInput.value = dataUrl;

            alert("Captura lista. Ahora presiona 'Procesar captura'.");
        });
    }
});