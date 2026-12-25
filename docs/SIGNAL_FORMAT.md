# IRIS IMAGE signal format

Format 1, used by IRIS-30s and IRIS-60s. Format 0, the one of version 0.1.0, differs only in the plan (see [Picture](#picture)); this version still reads it, but 0.1.0 cannot read format 1. The reference is the code, in `iris/`: `modem.py` (picture), `ficha.py` (details), `peticion.py` (short messages) and `aviso.py` (audible preamble). Where the text and the code differ, the code is right.

## Physical layer

| | |
|---|---|
| Sampling | 12 kHz, audio for USB |
| Carriers | 49, from 300 to 2700 Hz, every 50 Hz |
| Symbol | 20 ms + 4 ms guard interval = 24 ms |
| Length | 1250 symbols (30 s) or 2500 (60 s) |
| Pilots | cells where `(k - 4n) mod 12 = 0` (n: symbol, k: carrier), amplitude √2, pseudo-random QPSK phases |
| Occupied bandwidth | about 2.6 kHz at -40 dB (simulated) |

Pseudo-random values (pilot phases, position of the header and order of the picture cells) come from NumPy's `default_rng(7300)`, called in the order of the `Mapa` class.

## On the air

1. **Melody**: six short dual tones, at least 6 dB below the peak of the picture. Receivers can use it to know that a picture is coming.
2. **CW identification**: `DE <callsign>`, 650 Hz, 25 words per minute.
3. **The picture**: 1250 or 2500 OFDM symbols.
4. **CW identification** again.

## Digital header

| Bits | Content |
|---|---|
| 3 | format (0 or 1) |
| 5 | length of the details, in blocks of 16 bits (0: none) |
| 60 | callsign, 10 characters of 6 bits |
| 24 | mean of Y, Cb and Cr |
| 544 | scale of the 136 groups of coefficients, 4 bits each |
| 16 | check: low 16 bits of CRC-32 over one byte per bit |

Convolutional code K=15, rate 1/4, generators 46321, 51271, 63667, 70535 (octal), 14 tail bits. QPSK, 3 dB above the mean. One copy every 10 s (3 or 6), each spread at random over its own part of the transmission, so a late start still finds a complete one.

## Details

Same protection and number of copies as the header. Ten presence bits and then, only if present: addressee, locator (4 or 6 characters), RSV, date and time in UTC, power in dBm, reference, SNR measured (-10 to 53 dB), request (`PSE HD`, `PSE AGN`), picture number (0 to 255) and name. Padded to 16 bits, with a 16-bit check.

## Picture

1. 640 x 480 RGB to Y, Cb, Cr, with colour at half the resolution.
2. One DCT over each whole plane, with no blocks, after removing the mean.
3. The coefficients are divided into 136 groups by horizontal and vertical frequency (64 for Y, 36 each for Cb and Cr). For each group, the scale is a power of two.
4. From those scales alone, both ends calculate the same plan: which coefficients are sent, with what power and how many times. It is the best share of power for 5 dB of SNR per cell. The strongest are repeated up to 40 times; the faintest are not sent.
   - **Format 1** decides coefficient by coefficient. The scale of each one is interpolated between the centres of the neighbouring groups, on a logarithmic frequency axis, and then corrected so that each group keeps its energy. Scales are integers, in 1/16 of an octave, and the water level is searched in steps of 1/64: both ends must reach exactly the same plan, as one coefficient more or less would shift all the rest. Groups with scale 0 are never sent.
   - **Format 0** decides whole groups. When the next group did not fit, its cells were sent empty: up to a third of them in 30 s with a detailed picture.
5. Each coefficient, divided by its scale and limited to ±4, is the **analogue amplitude** of the real or imaginary part of a cell. The order is shuffled over the whole transmission.

The transmitter clips the peaks and corrects the error on the coefficients that matter most. That is up to each transmitter and does not affect compatibility.

## Receiver

It is free to do as it likes. This one finds the timing with the guard interval and the pilots, estimates the channel cell by cell, weights each value by its noise, follows clock drift and audio dropouts, adds earlier receptions of the same picture and reduces the grain according to the noise measured in each group.

## Short messages

A CW identification followed by 125 symbols (3 s) with other pilots (`default_rng(7301)`): version (3 bits), from and to (10 characters each), type (`PSE HD`, `PSE AGN`, `REPORT`), picture number, SNR, RSV and a 16-bit check. 169 bits, the same convolutional code, 15 copies.
