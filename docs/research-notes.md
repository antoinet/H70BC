# How this was found

These notes show how the picture format was worked out, including what did not work. They may save you time with another model.

## The path

1. **Official API.** `scan` and `devStatus` answered at once, so the network side was fine.
2. **Razer.** The `status` query said the curtain supports it. A test that lit one segment after another showed 20 whole
   strings, from right to left. Good for effects, useless for pictures.
3. **Is `ptReal` alive?** Sending the Bluetooth "off" packet and then reading `devStatus` proved that it is, without needing to know any picture format.
4. **Borrowed formats.** Picture formats from other models were tried one by one. None worked (see below).
5. **The scene library.** Govee's public list for the H70BC revealed scene data with `89 50 4E 47` in it, the signature of a PNG file. Decoding
   it gave a 20 × 20 image. Now the picture format was known, and only the wrapping was missing.
6. **A Bluetooth recording.** An Android phone logged what the app sends for a known scene. Comparing it with the library data showed the missing
   bytes: `0C 53` where every guess had used `58`.
7. **Confirmation.** Packets built from scratch matched the recording byte for byte, and then worked over the LAN.

The lesson: two views of the same known picture, one from the library and one from the recording, settled in minutes what guessing could not.

## What did not work

Each try started from a solid colour, so any reaction was visible.

| Attempt | Result |
| --- | --- |
| H70B3 picture (`A4` packets, `58 5F`) | no picture |
| H6022 drawing (`A3`, `58 5A`) | no drawing; the curtain returned to its stored animation |
| H61A0 and H70C5 finger sketches (`A3`, `03`) | nothing |
| Library scene as `58 5A`, `58`, `58 34` or `34` | stored animation returned |
| Library scene as `02 34` | colours flashed, then solid red: accepted, but read as another kind of scene |
| Library scene as `05`, `04` or `03` | stayed red from the try before |
| `58 50` to `58 5F`, each with `A3` and `A4` packets | no picture |

"Stored animation returned" is misleading. It only means that the final `33 05` command was understood, not the upload.

## Recording the Govee app on Android

1. In the developer options, set **Bluetooth HCI snoop log** to **Enabled**, not "filtered".
2. Restart the phone. Switching Bluetooth off and on is not always enough.
3. Turn off Wi-Fi and mobile data, or the app may use the cloud instead.
4. Use the app: apply a known scene, then a simple drawing.
5. Collect the log. A normal bug report contains it on many phones. On the Samsung phone used here it did not, and the log came from the
   hidden SysDump menu instead (dial `*#9900#`, run dumpstate/logcat, copy to the SD card).

Keep the log private. It can contain traffic from other Bluetooth devices, and a bug report holds much more personal data. Never publish
`A1` packets, because Govee devices receive Wi-Fi passwords in them during setup.

[govee-ha-show](https://github.com/gavin-vbmedia/govee-ha-show) has tools and notes for decoding these logs, including encrypted ones.

## Open questions

- How are **GIFs** sent, and how many frames can the curtain store?
- What do **duration**, **show type** and a layer brightness of 255 do?
- Do motions **1** and **4** to 10 work? The H6022 also has diagonals and rotation.
- How many **layers** are possible? Shops mention five canvases in the app; two were seen in the recording.
- How is the **Fire** scene (data starting with `32`) wrapped?
- What is the highest frame rate, and the largest datagram the curtain accepts?
- Does an uploaded picture survive a power cut?
- Does all of this work on the **H70B1**?

Answers are welcome as issues or pull requests. Please include your model and firmware versions.
