# IRIS IMAGE user guide

## Before you start

Open **Settings** and write your callsign, where the receiver audio comes from (**Receive audio from**), where the transmit audio goes (**Transmit audio to**) and how the radio is keyed (**Transmit control**):

| Method | For | Reads frequency and mode |
|---|---|---|
| TCI | Thetis, ExpertSDR | yes |
| CAT, Kenwood commands | Kenwood, Elecraft and Thetis (`127.0.0.1:13013` or a COM port) | yes |
| Hamlib (rigctld) | most Icom, Yaesu and other radios; start `rigctld` first | yes |
| Serial line | interfaces with PTT by RTS or DTR | no |
| VOX or manual | any radio: the program only plays the audio | no |

On the radio: USB, a transmit filter from 250 to 2750 Hz, no compressor and no equaliser. Set the level so that the ALC does not act. With VOX, any other sound that Windows sends to that device is transmitted too.

The band plan is only checked if the radio reports its frequency, and it is the IARU Region 1 one. Elsewhere, turn it off in Settings and follow your own.

### Thetis with a single virtual cable

Create a new TX profile **before** changing anything, because Thetis saves changes into the active profile. In it: VAC1 with input `CABLE Output` and output `CABLE Input`, TX gain 0, no EQ, CFC or phase rotator, filter 250-2750, MON off. Stay in USB: DIGU loads another profile. To go back to voice, choose your usual profile.

## The window

![The window while a picture is being designed and another one arrives](images/design.jpg)

At the top, two modes: **Receive** and **Transmit**. The radio is always listening, even while a recording is being read; the only pause is while you transmit. If a picture was arriving, what had been received is kept. **The orange button, the only one that transmits, exists only in Transmit.** On the left you see what the radio is doing (`RX 14230.0 USB`) or, in orange, what is wrong. While transmitting, the whole bar turns red, with the time left and **Stop**.

On the right, the **version** in use. Click it for the About window. It turns green when an update is ready.

### The Receive button

It lights up in blue as soon as something arrives: **Signal detected**, then who is calling whom, and it fills up as the seconds go by. It does not take you away from the editor or from a line that you have opened: the new line blinks in the log until you click it. Otherwise the window goes to it by itself. A number shows how many receptions you have not seen. If the window is behind others or minimised, it flashes in the taskbar. It makes no sound, so that nothing gets into the transmitted audio. When only its outline is lit, you are looking at something saved: click it to go back to live.

### Receive

With nothing selected, the iris shows the live audio: each angle is a frequency (0 Hz at the top, 3000 Hz at the bottom) and sound moves outwards from the pupil. Strong signals are amber.

When something arrives it says **Signal detected**: sometimes already with the opening melody, otherwise a few seconds into the picture. Once the header is read you see who sends it, whether they call CQ or whom they answer, the distance and the bearing, while the picture gets clearer. If it cannot be read, it tells you that it was too weak. **Open recording** looks for pictures in a recording of up to 30 minutes: WAV, MP3, M4A, OGG or FLAC.

### The log

Newest at the top. Green: calling CQ. Red: for you. Yellow: sent by you. No colour: between other stations, or not known. The big number is the SNR at which you received it; for what you send, the SNR at which they say they received you, if a report arrives. RPT, AGN and HD are short messages, with no picture. What you send appears as soon as it starts, as **Transmitting**, and the window goes to it (press **Transmit** at the top to return to your design); if you stop it, it stays as **Cancelled**, and if the radio fails, as **Not sent**.

**Clear** empties the list without deleting anything. **Show older** brings it all back. Cleared pictures still count to add up repeats.

Click a line to look at it. There are three ways to answer, and all of them only prepare the message in Transmit:
- **Reply with a picture**: your design, with the callsign and the report filled in and the picture they sent you in a corner.
- **Report only** and **Ask to repeat**: a short message of about 7 s, with no picture. It is a sentence whose values you can change. **Cancel** goes back to the line.

If somebody asks you to repeat a picture, the main button prepares exactly the same one, with the same number, so they can add both. For your own transmissions there is **Send again** and **Edit a copy**. **Remove** moves the line to the `galeria\deleted` folder, inside the data folder.

### Transmit

What you see is exactly what is sent. At the bottom right: who it is for (**Call CQ** goes back to CQ), **IRIS-30s** or **IRIS-60s**, and the orange button with the total time.

- **IRIS-30s** is quicker: good signals, busy frequencies. **IRIS-60s** has more detail and copes better with weak signals and fading.
- **Preview**, under the orange button, shows how the picture would arrive in each mode with a perfect signal: the real transmission, read by the real receiver, with no noise. Switch between **Original**, **IRIS-30s** and **IRIS-60s** to compare. On the air it can arrive like that or worse, never better. It does not transmit.
- **Change photo**: you can also drop or paste one. **Crop**: framing, rotation, mirror, or a plain background.
- **Text**: 20 styles; each text is a layer. The corners change the size, the sides the width, and the orange dot rotates it. **Fit** makes it as big as possible. **Your call**, **Their call**, **Locator** and **Report** insert values that update themselves. When you reply, a text that starts with CQ changes by itself to "F4XYZ DE EA3GNU", and moves or shrinks if it no longer fits. The design keeps the CQ, and **Call CQ** brings it back. A CQ in the middle of a sentence, or one that you type while replying, is left alone. Once the reply has been sent, going back to Transmit starts a new CQ.
- A text can have **several lines** (Enter), aligned **Left**, **Center** or **Right**. To change only a part, select it with the mouse, in the text box or with a double click on the picture (keep the button down to take more words): font, size, width, weight, spacing and color then apply only to it. **Whole text** goes back to changing everything.
- **Effects**, **Frame** and **Templates**, where you can also save your own designs.
- **Their picture**, only when replying: the other station's picture. It goes by itself to the corner where it covers least text. You can choose the corner, size and border, drag it, stretch it or remove it. It is not saved inside your designs, and **Call CQ** removes it.
- Keys: Ctrl+Z and Ctrl+Y, Ctrl+D duplicates, Delete removes, the arrows move (with Shift, 10 at a time). Hold Alt while dragging to avoid snapping to the centre.

Your name, locator and power travel with the picture; write them once, in **Settings**.

It does not transmit if the radio does not answer, is already transmitting, is in CW or FM, or is outside the segments of the chosen band plan.

### When you close the program

Everything is saved as you change it: design, original photo, selected line, unfinished reply, and the size and place of the window. Only the Undo list is lost.

## Repeats

If the same picture from the same station arrives again within 24 hours, both receptions are added: "Sum of 2 receptions". One can last 30 s and the other 60. It must be the same picture: use **Send again**, without changing anything. Up to the 12 latest receptions are added.

Playing the same recording twice does not add up. Neither does a picture sent with version 0.1.0 and another sent with a later one, because the signal format changed in 0.2.0: later versions read both formats, but 0.1.0 cannot read the new one. **Remove** also takes a picture out of the sums.

## Updates

The program looks for a new version when it starts and every six hours. It downloads it in the background and installs it when you close the program, or at once with **Restart and update** in the About window. After updating, check the version at the top right. Your settings, log and designs are kept.

If an update fails twice, the program stops trying and offers the download page. You can turn updates off in the About window.

## Your data

Everything is in `%LOCALAPPDATA%\IRIS IMAGE` (**Data folder**, in the About window): settings, pictures, designs and a `log.txt` that helps with problem reports. Uninstalling does not delete it. To keep it somewhere else, set the environment variable `IRIS_IMAGE_DATA` to that folder.

## If something goes wrong

| What you see | What to check |
|---|---|
| No receiver audio / Receiver is silent | The device in **Receive audio from**, and that the radio or SDR program sends audio to it |
| Receiver is too loud | Lower the audio that reaches the computer |
| *TCI, CAT or Hamlib* is off | That the SDR program or `rigctld` is running, and the address |
| The last signal was too weak to read | Ask for a repeat, better in IRIS-60s: both receptions are added |
| A strong whistle on the frequency | It can prevent decoding when the signal is weak: use the notch filter of your receiver |
