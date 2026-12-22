# Danilo Servando
# EE Tools Project

# Gonna make an ECG using a raspberry pi pico and an AD8232 module
# AD8232 datasheet: https://www.analog.com/media/en/technical-documentation/data-sheets/ad8232.pdf

# will use the OLED display code to make the ECG waveform and display BPM
# will use a buzzer and LED to indicate heartbeats
# gonna try to collect the data and add some machine learning to detect anomalies
# also starting this this in VS Code and will move to THONNY later

# Importing necessary libraries
# need OLED, Machine, ADC, Pin, I2C, time

import machine, time, sdcard, uos # type: ignore
from machine import Pin # type: ignore

# pasting the OLED lecture imports to use in this project
from machine import Pin, I2C, ADC # type: ignore
from ssd1306 import SSD1306_I2C # type: ignore
import framebuf # type: ignore


print("Start")
xAxis = 0 # horizontal axis initialized at 0, or the farthest left
yAxis = 32 # vertival axis at the center of the oled: 64/2 = 32
# x axis pins must go from 0 to 128
# y axis pins must go from 0 to 63
HEARTBEAT_THRESH_HIGH = 5000 # threshold for debounce
HEARTBEAT_THRESH_LOW = 1000
QRS_DETECTED = False # boolean flag for QRS complex detection (the big spike)
# set up a buzzer to count bpm, from here i can 
b = machine.PWM(Pin(16)) # buzzer on pin 16
b.duty_u16(0) # turn off the buzzer
BPM_BUZZ = 1000 # frequency for buzzer in Hz
ecgPin = ADC(2)  #
BPM_LED = (Pin(18, Pin.OUT)) # putting a red LED to blink every beat
BPM_LED.value(0) # initialize led to 0 (OFF)
bpm = 0 # initialize the beats per minute to 0
lastbeat = 0 # initialize to 0

#setting up the sd card reader 
# reference code: https://github.com/garyexplains/examples/blob/master/Raspberry%20Pi%20Pico/sdcard_spi/main.py
# micropython code to get started on the sd card reader

# need to get ecg output and put it into the sd card as a csv file

# Assign chip select (CS) pin (and start it high)

# setting up the sd card reader 
# reference code & sd driver : https://github.com/garyexplains/examples/blob/master/Raspberry%20Pi%20Pico/sdcard_spi/main.py
# sd card website: https://diyables.io/products/micro-sd-card-adapter-module-reader
# micropython code to get started on the sd card reader

# goal:  get ecg output and put it into the sd card as a csv file
# Assign chip select (CS) pin (and start it high)
cs = machine.Pin(1, machine.Pin.OUT)
cs.value(1)
# Intialize SPI peripheral (start with 1 MHz)
spi = machine.SPI(0,
                  baudrate=1000000,
                  polarity=0,
                  phase=0,
                  bits=8,
                  firstbit=machine.SPI.MSB,
                  sck=machine.Pin(2),
                  mosi=machine.Pin(3),
                  miso=machine.Pin(4))
# soemwhere here i need to print a message to make sure the sd card is nbeing detected
# Initialize SD card
sd = sdcard.SDCard(spi, cs)

# Mount filesystem
vfs = uos.VfsFat(sd)
uos.mount(vfs, "/sd")

# Create a file and write something to it
with open("/sd/ecg_waveform_log.csv", "w") as file:
    file.write("time_ms,ecg_raw_data\r\n")
#file = open("/sd/ecg_waveform_log.csv", "a")

 
#   deleted the chat to get it running wthout the sd c card stuff aafain 
# tools for OLED screen 128x64
#create object of ssd 1306
i2c = I2C(1,sda=Pin(14),scl=Pin(15),freq=400000)
#create oled screen object
oled = SSD1306_I2C(128,64,i2c)
# clear oled screen and add a title... basically initalizing the oled screen
oled.fill(0)
#oled.text("Heartbeat", 9,1)
#oled.show()


# helper functions
# setting up ADC for reading ECG data from AD8232
# need to scale the ecg data to fit inside of the OLED display

def convert_ECG(i,in_min,in_max,out_min,out_max):
    return(i - in_min)*(out_max-out_min)//(in_max-in_min)+out_min
# now gotta set soemthing up to have the ECG waveform

# define a function to play the notes then insert it in the button presses later
#def buzzer(frequency,duration):
 #   b.freq(frequency)
  #  b.duty_u16(30000) # volume
   # time.sleep_ms(duration)
    #b.duty_u16(0) # turn off the buzzer

# activeBeat = False
while True:
        
        rawecgValue = (ecgPin.read_u16())
        ecgValue = convert_ECG(ecgPin.read_u16(), 0, 65535, 63, 0)
        beatLatch = time.ticks_ms() # track each time a heartbeat happens, not really a latch111

        file = open("/sd/ecg_waveform_log.csv", "a")
        file.write(f"{beatLatch},{rawecgValue},{bpm}\n")
        file.close()

        # not having leads loose just makes floating/inconsitent readings        # to flatline: unplug plus lead from AD8232
        # to get a reading: plug plus lead back in
        # checkpoint 1:  got the OLED to display something,
        # need to display pixels not text

        # need to make the LED and Buzzer go High when the QRS complex is detected
        # this should be when the ecgValue goes above a HEARTBEAT_THRESH
        
        # BPM DETECTION LOGIC
        # if were not already in a heart beat and the heart beat threshold was passed
        # then the a new heartbeat has been detected
        # at this time the LED and buzzer should go HIGH
        if (not QRS_DETECTED) and (rawecgValue > HEARTBEAT_THRESH_HIGH):
            QRS_DETECTED = True 
            # now what to do when a heartbeat is detected
            if lastbeat != 0: # to avoid division by 0 error, if the last beat is not 0 then move on
                interval = time.ticks_diff(beatLatch, lastbeat)
                
                if 300 < interval < 2000:            # parameters of the interval (##)
                    bpm = int(60_000/interval)
                else: 
                    bpm = 0 # trying to screen for garbage data
            
            lastbeat = beatLatch
            
            print(f"{beatLatch},{rawecgValue},{bpm}")
            BPM_LED.value(1) # turn on the bpm led when a new beat is detected
            QRS_DETECTED = True
        
            # log the sample in the sd card inside of the main loop

            #file.write(f"{beatLatch},{rawecgValue}\n")
            #file.close()        
        
            # the reset after a beat is detected
        # elif QRS_DETECTED and ecgValue < HEARTBEAT_THRESH - 1500:
        elif QRS_DETECTED and rawecgValue < HEARTBEAT_THRESH_LOW:
            QRS_DETECTED = False
            # activeBeat = False
            BPM_LED.value(0) # turn off the bpm led when the beat is over
            
        # if time.ticks_diff(beatLatch, lastbeat) > 300: # if there is debounce time of 300ms
          #   oled.show()
           #  displayTimer = time.ticks_ms()
        #  else:
        #     bpm = 0
            # lastbeat = beatLatch
            # buzzer(BPM_BUZZ,100) # play the buzzer sound for 100 ms
            # if the ecgValue goes below the threshold, then the heartbeat is over


        #BPM_LED.toggle() # bpm led toggle test.. turns the ecg into a clock
        #time.sleep(0.5)  
        if xAxis > 0:
            # for the ECG WAVEFORM
            oled.line(xAxis-1, yAxis, xAxis, ecgValue,1) # connecting the previous point to the current point
        yAxis = ecgValue # updating the yAxis to the current ecgValue for
        oled.show()
        xAxis += 1 # creating a loop that increases by 1 each iteration
        # for the BPM displayed on the oled
        if QRS_DETECTED:
            oled .fill_rect(0,0,128,10,0) # remove "Heartbeat"
            oled.text(f"BPM: {bpm}", 0,0) #  prioritize getting the data on the sd card 
            oled.show()
        
        if xAxis >= 128: # creating the rightmost limit.. the 128th pixel
            xAxis = 0 # so if the x value passes the 128 pixwl, the x value resets to 0
            oled.fill(0)
            # oled.text("Heartbeat", 9,1)
            time.sleep_ms(4)
