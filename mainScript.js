// Get the canvas element
const canvas = document.getElementById('myCanvas');
const ctx = canvas.getContext('2d');

let currentMode = 'parametric'

// --- DIAGNOSTICS: check these in your browser console ---
console.log("Canvas element found:", canvas);
console.log("Canvas width:", canvas.width);
console.log("Canvas height:", canvas.height);
console.log("Current mode:", currentMode);

// Get control containers
const parametricModeControls = document.getElementById('parametricModeControls');
const interactiveModeControls = document.getElementById('interactiveModeControls');

// Set the canvas size (Really important!)
canvas.width = window.innerWidth;
canvas.height = 600;

// Track state?
let startPoint = null; // This will store the first click position
let isDrawing = false;

// Environment Values
let airspeedMach = 2.0; // Default
let temperatureKelvin = 293.15; // 20 degrees C

// Physics Constants
const GAMMA = 1.4;
const R     = 287; // J/kg*K

// Get elements
const airspeedSlider   = document.getElementById('airspeedSlider');
const airspeedInput    = document.getElementById('airspeedInput');
const airspeedUnit     = document.getElementById('airspeedUnit');
const temperatureInput = document.getElementById('temperatureInput');

// --- Speed of Sound ---
function getSpeedOfSound() {
    return Math.sqrt(GAMMA * R * temperatureKelvin);
}

// --- Airspeed Conversions ---
function machToCurrentUnit(mach) {
    switch(airspeedUnit.value) {
        case 'mach': return mach;
        case 'ms':   return mach * getSpeedOfSound();
    }
}

function currentUnitToMach(value) {
    switch(airspeedUnit.value) {
        case 'mach': return value;
    }
}


// Parallelogram Mode Parameters
let parallelogramWidth = 400;
let parallelogramHeight = 75;
let parallelogramAngle = 5; // Degrees
let paraCenterX = window.innerWidth / 2;
let paraCenterY = canvas.height / 2;

console.log(paraCenterX, paraCenterY);

// Get control for sliders
const widthSlider = document.getElementById('widthSlider');
const widthInput = document.getElementById('widthInput');

const heightSlider = document.getElementById('heightSlider');
const heightInput = document.getElementById('heightInput');

const angleSlider = document.getElementById('angleSlider');
const angleInput = document.getElementById('angleInput');

// Listen for clicks on the canvas
canvas.addEventListener('click', function(event) {
    // Check mode
    if (currentMode !== 'interactive') return;

    // Get mouse position
    const rect = canvas.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;

    if (startPoint == null) {
        // If this is the first click
        startPoint = { x: x, y: y};
        isDrawing = true;
        console.log('Start point set:', startPoint);
    } else {
        //Second click - draw the line
        drawLine(startPoint.x, startPoint.y, x, y);

        // Reset for next line
        if (lines.length > 2 &&
            lines[lines.length - 1].x2 === lines[0].x1 &&
            lines[lines.length - 1].y2 === lines[0].y1) {
                // Shape is closed so lets finsih the drawing process
            isDrawing = false;
            startPoint = null;
            redrawCanvas();
            console.log('Shape is Closed!')
        } else {
            startPoint = {x: x, y: y};
            isDrawing = true;
        }
    }

});

// Listen to the mouse movement and show the preview of the line
canvas.addEventListener('mousemove', function(event) {
    // Check mode
    if (currentMode !== 'interactive') return;
    if (!isDrawing) return; // Show preview if we have a start point

    const rect = canvas.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;

    // Incorporate snapping for preview
    let snapped = snapToFirstVertex(x, y);

    // Redraw everything
    redrawCanvas();

    // Draw preview line
    drawPreviewLine(startPoint.x, startPoint.y, snapped.x, snapped.y);
    if (snapped.x !== x || snapped.y !== y) {
        ctx.beginPath();
        ctx.arc(snapped.x, snapped.y, 8, 0, 2 * Math.PI);
        ctx.strokeStyle = 'white'
        ctx.lineWidth = 2;
        ctx.stroke();
    }
});


// Add click event listener for reset button
const resetButtonInteractive = document.getElementById('resetButtonInteractive');
if(resetButtonInteractive) {
    resetButtonInteractive.addEventListener('click', clearCanvas);
}

// Add click event listener for the calculate button PARAMETRIC
const calculateButton = document.getElementById('calculateButton');
if(calculateButton) {
    calculateButton.addEventListener('click', calculatePressures);
}

// Event listeners for the tabs
const parametricModeTab = document.getElementById('parametricModeTab');
const interactiveModeTab = document.getElementById("interactiveModeTab");

// Listens for parametric mode swap
parametricModeTab.addEventListener('click', function() {
    currentMode = 'parametric';

    //Update tab appearance
    parametricModeTab.classList.add('active');
    interactiveModeTab.classList.remove('active');

    parametricModeControls.style.display = 'block';
    interactiveModeControls.style.display = 'none';

    clearCanvas();
    drawParallelogram();
    // DRAW PARALLELOGRAM HERE


    console.log("User Switched to Parametric Mode");
});

// Listens for interactive mode swap
interactiveModeTab.addEventListener('click', function() {
    currentMode = 'interactive';

    // Adjust tab states
    interactiveModeTab.classList.add('active');
    parametricModeTab.classList.remove('active');

    parametricModeControls.style.display = 'none';
    interactiveModeControls.style.display = 'block';

    clearCanvas();

    console.log("User Switched to Interactive Mode");
});


// Store permanent lines
let lines = [];

// Parametric Mode changes for width
widthSlider.addEventListener('input', function(){
    // Get new value from slider
    parallelogramWidth = parseInt(this.value);

    // Update number input to match
    widthInput.value = parallelogramWidth;

    // Redraw the shape
    drawParallelogram();

    console.log("Width changed to: ", parallelogramWidth);
});

// Listen for number input changes for width
widthInput.addEventListener('input', function() {
    // Get value from input
    parallelogramWidth = parseInt(this.value);

    // Update the slider to match
    widthSlider.value = parallelogramWidth;

    // Redraw the shape
    drawParallelogram();
    
    console.log("Width changed to: ", parallelogramWidth);

});


// Parametric Mode changes for height
heightSlider.addEventListener('input', function(){
    // Get new value from slider
    parallelogramHeight = parseInt(this.value);

    // Update number input to match
    heightInput.value = parallelogramHeight;

    // Redraw the shape
    drawParallelogram();

    console.log("Height changed to: ", parallelogramHeight);
});

// Listen for number input changes for height
heightInput.addEventListener('input', function() {
    // Get value from input
    parallelogramHeight = parseInt(this.value);

    // Update the slider to match
    heightSlider.value = parallelogramHeight;

    // Redraw the shape
    drawParallelogram();
    
    console.log("Width changed to: ", parallelogramHeight);

});

// Parametric Mode Changes for Angle
angleSlider.addEventListener('input', function(){
    // Get value from Slider
    parallelogramAngle = parseFloat(this.value);

    // Update number from input to match
    angleInput.value = parallelogramAngle;

    // Redraw the shape
    drawParallelogram();

    console.log("Angle changed to: ", parallelogramAngle);
});

// Listen for the number input changes for height
angleInput.addEventListener('input', function() {
    // Get value from input
    parallelogramAngle = parseFloat(this.value);

    // Update value on slider
    angleSlider.value = parallelogramAngle;

    // Redraw the parallolgram
    drawParallelogram();

    console.log('Angle changed to: ', parallelogramAngle);
});


function drawLine(x1, y1, x2, y2) {
    // Save Line
    let endPoint = snapToFirstVertex(x2, y2);
    lines.push({x1, y1, x2: endPoint.x, y2: endPoint.y});

    // Test: Draw a line
    ctx.beginPath();
    ctx.moveTo(x1,y1);
    ctx.lineTo(endPoint.x, endPoint.y);
    ctx.strokeStyle = 'white';
    ctx.lineWidth = 2;
    ctx.stroke();  
}


function drawPreviewLine(x1, y1, x2, y2) {
    // function to draw a preview
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.strokeStyle = 'gray';
    ctx.lineWidth = 1;
    ctx.setLineDash([5, 5]);
    ctx.stroke();
    ctx.setLineDash([]);
}

function redrawCanvas() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Add all lines
    for (let line of lines) {
        ctx.beginPath();
        ctx.moveTo(line.x1, line.y1);
        ctx.lineTo(line.x2, line.y2);
        ctx.strokeStyle = 'white';
        ctx.lineWidth = 2;
        ctx.stroke();
    }
}



function clearCanvas() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    startPoint = null;
    isDrawing = false;
    lines = [];
}




function calculatePressures() {

    if (currentMode = 'parametric') {
    
        // Determine Half Wedge Angle 
        let theta = Math.atan(parallelogramHeight / parallelogramWidth) * (90 / Math.PI);

        // Prepare values and send to Python
        let payload = {
            mach: airspeedMach,
            temperature: temperatureKelvin,
            half_wedge_angle: theta,
            alpha: parallelogramAngle
        };

        fetch('http://127.0.0.1:5000/calculate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload) // Convert JS to JSON string
        })
        .then(response => response.json())  // parse the response as JSON
        .then(data => {
            // data is now a JS object matching your Python dictionary
            if (data.error) {
                console.log("Solver error:", data.error);
                alert(data.error);
                return;
            }
    
            // Log results for now — we'll display them properly later
            console.log("Cp_AB:", data.Cp_AB);
            console.log("Cp_BC:", data.Cp_BC);
            console.log("Cp_AD:", data.Cp_AD);
            console.log("Cp_DC:", data.Cp_DC);
            console.log("CL:",    data.CL);
            console.log("CD:",    data.CD);
            console.log("Shock Angle Key", data.shock_angles)})
            let reaction_edges = data.shock_angles;
        .then(data => {
            // Lets try to plot the data we have

        })
        .catch(error => {
            // This fires if Flask is not running or unreachable
            console.log("Could not reach server:", error);
            alert("Could not reach server. Is Flask running?");
        });

    } else (verifyCanvas()); {

        // Run the calculate pressure stuff
        alert("Shape is a valid Polygon! Commencing analysis!");
        console.log("Loading... [ STATUS: PRESSURE CALCULATION ]")
    }
}

function verifyCanvas() {
    if (lines.length < 3) {
        alert("Please draw a valid shape first!");
        return false;
    }

    if (!isShapeClosed(lines)) {
        alert("Polygon candidate is NOT closed! Please connect the last point to the first!");
        // no easy way to guarantee this rn. ////////////////////////////////////////////// Fix this
        return false;
    }

    if (!isConvex(linesToVertices(lines))) {
        alert("This shape is unfortunately not convex. This solver does not supposed concave polygons yet.");
        return false;
    }

    return true;
}

function snapToFirstVertex(x, y) {
    if (lines.length === 0) {
        return {x: x, y: y};
        // NO lines so don't snap
    }

    // Figure out first point
    let firstPoint = {x: lines[0].x1, y: lines[0].y1};

    // Figure out distances
    let dx = x - firstPoint.x;
    let dy = y - firstPoint.y;
    let distance = Math.sqrt(dx*dx + dy*dy);

    // Snap threshold (PIXELS)
    let threshold = 10;

    if (distance < threshold) {
        return firstPoint;
        // Snap! We are within the threshold!
    }

    return {x: x, y: y};
    // NO Snap! We aren't within threshold!
}


// --- Single update function ---
function updateFlowConditions() {
    console.log(
        "Mach:", airspeedMach.toFixed(2),
        "| Temp:", temperatureKelvin.toFixed(2), "K",
        "| Speed of sound:", getSpeedOfSound().toFixed(2), "m/s"
    );
}

// --- Airspeed Listeners ---
airspeedSlider.addEventListener('input', function() {
    airspeedMach = currentUnitToMach(parseFloat(this.value));
    airspeedInput.value = parseFloat(this.value).toFixed(2);
    updateFlowConditions();
});

airspeedInput.addEventListener('input', function() {
    airspeedMach = currentUnitToMach(parseFloat(this.value));
    airspeedSlider.value = parseFloat(this.value);
    updateFlowConditions();
});

airspeedUnit.addEventListener('change', function() {
    // Update slider min/max to match the selected unit
    if (airspeedUnit.value === 'mach') {
        airspeedSlider.min = 1;
        airspeedSlider.max = 10;
        airspeedSlider.step = 0.1;
    } else {
        // m/s range derived from Mach 1–10 at current temperature
        airspeedSlider.min  = (1  * getSpeedOfSound()).toFixed(0);
        airspeedSlider.max  = (10 * getSpeedOfSound()).toFixed(0);
        airspeedSlider.step = 10;
    }

    // Convert displayed value to new unit — airspeedMach unchanged
    let converted = machToCurrentUnit(airspeedMach).toFixed(2);
    airspeedInput.value  = converted;
    airspeedSlider.value = converted;
    updateFlowConditions();
});

// --- Temperature Listener ---
temperatureInput.addEventListener('input', function() {
    temperatureKelvin = parseFloat(this.value);

    // Refresh airspeed display since speed of sound changed
    airspeedInput.value  = machToCurrentUnit(airspeedMach).toFixed(2);
    airspeedSlider.value = airspeedInput.value;
    updateFlowConditions();
});

function drawParallelogram() {
    if (currentMode !== 'parametric') return;
    
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Angle Conversion (degrees to radians)
    let angleRad = parallelogramAngle * Math.PI / 180;

    // width *  cos(theta) + hieght * sin(theta)
    let startX = paraCenterX + Math.cos(angleRad) * parallelogramWidth / 2;
    let startY = paraCenterY + Math.sin(angleRad) * parallelogramWidth / 2;
    let endX = paraCenterX - Math.cos(angleRad) * parallelogramWidth / 2;
    let endY = paraCenterY - Math.sin(angleRad) * parallelogramWidth / 2;

    let bottomX = paraCenterX + Math.sin(angleRad) * parallelogramHeight / 2;
    let bottomY = paraCenterY - Math.cos(angleRad) * parallelogramHeight / 2;
    let topX = paraCenterX - Math.sin(angleRad) * parallelogramHeight / 2;
    let topY = paraCenterY + Math.cos(angleRad) * parallelogramHeight / 2;

    ctx.beginPath();
    // Top leading Edge
    ctx.moveTo(startX,startY);
    ctx.lineTo(topX,topY);
    
    // Top Trailing Edge
    ctx.lineTo(endX, endY);

    // Bottom Trailing Edge
    ctx.lineTo(bottomX, bottomY);

    // Bottom Leading Edge
    ctx.lineTo(startX, startY);
    ctx.setLineDash([10, 0])
    ctx.strokeStyle = 'black';
    ctx.lineWidth = 1;
    ctx.stroke();

    // Dashed line
    ctx.beginPath();

    // Top to bottom line
    ctx.moveTo(topX, topY);
    ctx.lineTo(bottomX, bottomY);

    // Front to end line
    ctx.moveTo(startX, startY);
    ctx.lineTo(endX, endY);
    ctx.setLineDash([10, 4])
    ctx.strokeStyle = 'brown';
    ctx.lineWidth = 0.5;
    ctx.stroke();

    console.log("Diamond Airfoil Successfully Defined");
}

if (currentMode === 'parametric') {
    drawParallelogram();
}
