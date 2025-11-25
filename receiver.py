from udpserver import UDPServer
import json

def onData(data):
    jsonData = json.loads(data)
    sensorType = jsonData["type"]
    timestamp = jsonData.get("timestamp")
    values = jsonData.get("values")

    if sensorType == "android.sensor.accelerometer":
        x, y, z = values
        print(f"Accelerometer: x={x}, y={y}, z={z}")

    if sensorType == "android.sensor.gyroscope":
        x, y, z = values
        print(f"Gyroscope: x={x}, y={y}, z={z}")

# Listen on all network interfaces on port 8080
server = UDPServer(address=("0.0.0.0", 8080))
server.setDataCallBack(onData)
server.start()
