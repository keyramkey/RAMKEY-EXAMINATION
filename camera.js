const video = document.getElementById('camera');
const canvas = document.getElementById('snapshot');
const photoData = document.getElementById('photo_data');
if(video){
navigator.mediaDevices.getUserMedia({ video: true })
    .then(stream => video.srcObject = stream)
    .catch(err => console.error("Camera error:", err));
}
function takePhoto() {
    const context = canvas.getContext('2d');
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    photoData.value = canvas.toDataURL('image/png');
}
