import serial
import time
import csv
from datetime import datetime
from statistics import mean, stdev

#Serial setup (Completed)
SERIAL_PORT = "COM3"
BAUD_RATE = 9600

#Sensor calibration setup (Completed)
ADC_REFERENCE = 5.0
ADC_MAX = 1023
VOLTAGE_DIVIDER_RATIO = 1.0
ACS712_SENSITIVITY = 0.185

#Energy accumulation setup (Completed)
total_energy = 0.0
previous_time = None
previous_power = None

#Arduino connection (Completed)
arduino = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
time.sleep(2)

#ACS712 offset calibration (Completed)
offset_samples = []

while len(offset_samples) < 40:
    line = arduino.readline().decode("utf-8", errors="ignore").strip()

    if "rawI:" in line and "rawV:" in line:
        try:
            raw_i = int(line.split("rawI:")[1].split()[0])
            offset_samples.append(raw_i)
        except (ValueError, IndexError):
            continue

zero_current_raw = mean(offset_samples)
noise = stdev(offset_samples)
offset_threshold = max(3, 3 * noise)

#CSV file setup (Completed)
with open("solar_data.csv", "w", newline="") as file:

    writer = csv.writer(file)

    writer.writerow([
        "Timestamp",
        "Voltage (V)",
        "Current (A)",
        "Power (W)",
        "Energy (Wh)",
        "Status"
    ])

    try:

        #Data collection function
        while True:

            line = arduino.readline().decode(
                "utf-8", errors="ignore"
            ).strip()

            if "rawI:" not in line or "rawV:" not in line:
                continue

            try:

                #Raw sensor data setup
                raw_v = int(line.split("rawV:")[1].split()[0])
                raw_i = int(line.split("rawI:")[1].split()[0])

                #Voltage calculation
                voltage = (
                    raw_v / ADC_MAX
                ) * ADC_REFERENCE * VOLTAGE_DIVIDER_RATIO

                #Current calculation
                current_difference = raw_i - zero_current_raw

                current_voltage = (
                    current_difference / ADC_MAX
                ) * ADC_REFERENCE

                #Offset error detection
                if abs(current_difference) <= offset_threshold:

                    current = 0.0
                    power = 0.0
                    status = "OFFSET / NO-LOAD"

                elif current_difference < -offset_threshold:

                    current = 0.0
                    power = 0.0
                    status = "INVALID"

                else:

                    current = current_voltage / ACS712_SENSITIVITY
                    power = voltage * current
                    status = "VALID"

                #Energy accumulation
                current_time = time.time()

                if previous_time is not None:

                    elapsed_hours = (
                        current_time - previous_time
                    ) / 3600.0

                    energy_increment = (
                        (previous_power + power) / 2
                    ) * elapsed_hours

                    total_energy += energy_increment

                previous_time = current_time
                previous_power = power

                #Serial monitor output
                timestamp = datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

                print(
                    f"V: {voltage:.3f} V | "
                    f"I: {current:.3f} A | "
                    f"P: {power:.3f} W | "
                    f"E: {total_energy:.4f} Wh | "
                    f"Status: {status}"
                )

                #CSV data logging
                writer.writerow([
                    timestamp,
                    round(voltage, 3),
                    round(current, 3),
                    round(power, 3),
                    round(total_energy, 4),
                    status
                ])

                file.flush()

            except (ValueError, IndexError):
                continue

    except KeyboardInterrupt:

        #Program termination
        print("Data collection stopped.")
        print(f"Total energy: {total_energy:.4f} Wh")

    finally:
        arduino.close()
