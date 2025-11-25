import bpy
from udpserver import UDPServer
import json
import math

# Get the default cube (or any object you want to control)
obj = bpy.data.objects.get("Cube")

if obj is None:
    print("Cube not found! Make sure there's a Cube object in the scene.")
else:
    print(f"Controlling object: {obj.name}")

def onData(data):
    jsonData = json.loads(data)
    sensorType = jsonData["type"]
    values = jsonData.get("values")
    
    if obj and sensorType == "android.sensor.rotation_vector":
        # Rotation vector gives us quaternion-like orientation
        x, y, z = values[0], values[1], values[2]
        
        # Map phone orientation to object rotation
        obj.rotation_euler[0] = x * math.pi  # Pitch
        obj.rotation_euler[1] = y * math.pi  # Roll
        obj.rotation_euler[2] = z * math.pi  # Yaw

# Listen on port 8080
server = UDPServer(address=("0.0.0.0", 8080))
server.setDataCallBack(onData)
server.start()
