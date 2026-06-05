function startExam(){
navigator.mediaDevices.getUserMedia({video:true})
.then(function(stream){
alert("Webcam Started. Exam Started.");
})
.catch(function(){
alert("Camera Permission Denied");
});
}