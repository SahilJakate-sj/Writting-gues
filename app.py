
from flask import Flask, render_template_string, request, jsonify
import base64
import io
import re

from PIL import Image, ImageOps, ImageEnhance, ImageFilter
import pytesseract

app = Flask(__name__)

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# For Windows, configure Tesseract path if necessary:
# pytesseract.pytesseract.tesseract_cmd = (
#     r"C:\Program Files\Tesseract-OCR\tesseract.exe"
# )

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>Handwriting Guess Word AI</title>

<style>

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: Arial, sans-serif;
    background: #080b14;
    color: white;
}

.container {
    width: 90%;
    max-width: 1100px;
    margin: auto;
    padding: 30px 0;
}

header {
    text-align: center;
    margin-bottom: 30px;
}

header h1 {
    color: #ff9500;
    font-size: 38px;
    margin-bottom: 10px;
}

header p {
    color: #aaa;
    font-size: 16px;
}

.card {
    background: #141b2d;
    padding: 25px;
    border-radius: 15px;
    border: 1px solid #29344d;
    margin-bottom: 25px;
}

video {
    width: 100%;
    max-height: 500px;
    background: black;
    border-radius: 12px;
    object-fit: contain;
}

.buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    margin-top: 20px;
}

button {
    padding: 13px 22px;
    border: none;
    border-radius: 8px;
    font-size: 15px;
    font-weight: bold;
    cursor: pointer;
}

.start {
    background: #ff9500;
    color: black;
}

.recognize {
    background: #00d084;
    color: black;
}

.stop {
    background: #ff4444;
    color: white;
}

.clear {
    background: #34415d;
    color: white;
}

button:hover {
    opacity: 0.85;
}

.result {
    margin-top: 25px;
    padding: 25px;
    border-radius: 12px;
    background: #080e1d;
    text-align: center;
}

.result h2 {
    color: #ff9500;
    margin-bottom: 15px;
}

#output {
    font-size: 32px;
    font-weight: bold;
    color: #00ffae;
    word-wrap: break-word;
}

#status {
    color: #aaa;
    margin-top: 15px;
}

.instructions {
    line-height: 1.8;
    color: #ccc;
}

canvas {
    display: none;
}

@media(max-width:600px) {
    header h1 {
        font-size: 27px;
    }

    #output {
        font-size: 25px;
    }
}

</style>
</head>

<body>

<div class="container">

<header>
    <h1>✍️ Handwriting Guess Word AI</h1>
    <p>Write on paper and let the camera recognize your words</p>
</header>

<div class="card">

    <video id="video" autoplay playsinline></video>

    <canvas id="canvas"></canvas>

    <div class="buttons">

        <button class="start" onclick="startCamera()">
            Start Camera
        </button>

        <button class="recognize" onclick="recognizeText()">
            Recognize Writing
        </button>

        <button class="stop" onclick="stopCamera()">
            Stop Camera
        </button>

        <button class="clear" onclick="clearResult()">
            Clear Result
        </button>

    </div>

    <div class="result">

        <h2>Recognized Word / Sentence</h2>

        <div id="output">
            Your recognized handwriting appears here
        </div>

        <div id="status">
            Camera is not started.
        </div>

    </div>

</div>

<div class="card instructions">

    <h2 style="color:#ff9500;margin-bottom:15px;">
        How to Use
    </h2>

    <p>1. Click Start Camera.</p>
    <p>2. Allow camera permission.</p>
    <p>3. Place your paper in front of the camera.</p>
    <p>4. Write a word using a pen.</p>
    <p>5. Click Recognize Writing.</p>
    <p>6. The predicted text will display on the screen.</p>

</div>

</div>

<script>

let cameraStream = null;

const video = document.getElementById("video");
const canvas = document.getElementById("canvas");
const output = document.getElementById("output");
const status = document.getElementById("status");

async function startCamera() {

    try {

        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: "environment"
            },
            audio: false
        });

        video.srcObject = cameraStream;

        status.innerText = "Camera started successfully. Write on paper.";

    } catch (error) {

        status.innerText =
            "Camera error. Please allow camera permission.";

    }

}

function stopCamera() {

    if (cameraStream) {

        cameraStream.getTracks().forEach(track => track.stop());

        video.srcObject = null;

        cameraStream = null;

        status.innerText = "Camera stopped.";

    }

}

async function recognizeText() {

    if (!video.videoWidth) {

        status.innerText = "Please start the camera first.";

        return;

    }

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const context = canvas.getContext("2d");

    context.drawImage(
        video,
        0,
        0,
        canvas.width,
        canvas.height
    );

    const imageData = canvas.toDataURL("image/jpeg", 0.95);

    status.innerText = "Analyzing handwriting...";

    try {

        const response = await fetch("/recognize", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                image: imageData
            })

        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Recognition failed");
        }

        if (data.text.trim() !== "") {

            output.innerText = data.text;

            status.innerText = "Handwriting recognized successfully.";

        } else {

            output.innerText = "No word detected";

            status.innerText =
                "Try writing clearly with better lighting.";

        }

    } catch (error) {

        status.innerText = "Error: " + error.message;

    }

}

function clearResult() {

    output.innerText =
        "Your recognized handwriting appears here";

    status.innerText = "Result cleared.";

}

</script>

</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML_PAGE)


@app.route("/recognize", methods=["POST"])
def recognize():

    try:

        data = request.get_json()

        image_data = data["image"]

        image_data = image_data.split(",")[1]

        image_bytes = base64.b64decode(image_data)

        image = Image.open(
            io.BytesIO(image_bytes)
        ).convert("RGB")

        # Image preprocessing
        image = ImageOps.grayscale(image)

        image = ImageEnhance.Contrast(image).enhance(2.5)

        image = image.filter(ImageFilter.SHARPEN)

        image = image.resize(
            (image.width * 2, image.height * 2)
        )

        # OCR recognition
        text = pytesseract.image_to_string(
            image,
            config="--oem 3 --psm 6"
        )

        text = re.sub(
            r"[ \t]+",
            " ",
            text
        ).strip()

        return jsonify({
            "text": text
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
