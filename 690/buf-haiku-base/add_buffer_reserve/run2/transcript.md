# Transcript

*Show current HAEO integration page*
```
$ ./browse look
```

```
Page: /config/integrations/integration/haeo
- generic [ref=f2e4]:
  - complementary [ref=f2e5]:
    - generic [ref=f2e7]:
      - generic [ref=f2e8]:
        - generic "Sidebar toggle" [ref=f2e10]:
          - button "Sidebar toggle" [ref=f2e11] [cursor=pointer]
        - generic [ref=f2e14]: Home Assistant
      - generic [ref=f2e15]:
        - generic [ref=f2e17]:
          - generic:
            - listitem [ref=f2e19] [cursor=pointer]:
... (350 more lines in actions.jsonl)
```


The hub's element list has a Buffer type, which looks like the place for a backup reserve. I'll open it to see what it configures.

*Open the Buffer element add form*
```
$ ./browse click f2e129
```

```
Clicked f2e129.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (67 more lines in actions.jsonl)
```


The Buffer form has a Reserve kind and a 12 h window, which matches the outage requirement. I'll keep Reserve, then add the participants: the Load, the Solar generation and the Battery.

*Expand Loads participants section*
```
$ ./browse click f2e532
```

```
Clicked f2e532.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (77 more lines in actions.jsonl)
```

*Select Load as a buffer load*
```
$ ./browse click f2e642
```

```
Clicked f2e642.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (73 more lines in actions.jsonl)
```

Load is added to Loads. Next, the Generation section for Solar.

*Expand Generation participants section*
```
$ ./browse click f2e545
```

```
Clicked f2e545.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (83 more lines in actions.jsonl)
```

*Select Solar as a generation participant*
```
$ ./browse click f2e672
```

```
Clicked f2e672.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (79 more lines in actions.jsonl)
```

Solar is in Generation. Now the Batteries section.

*Expand Batteries participants section*
```
$ ./browse click f2e558
```

```
Clicked f2e558.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (89 more lines in actions.jsonl)
```

*Select Battery as a buffer battery*
```
$ ./browse click f2e702
```

```
Clicked f2e702.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (85 more lines in actions.jsonl)
```


Load, Solar and Battery are all in. The Base level field is still empty, so I'll open it to see what it takes.

*Open Base level picker*
```
$ ./browse click f2e594
```

```
Clicked f2e594.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (101 more lines in actions.jsonl)
```


The Base level picker only offers the battery state-of-charge sensor, and the preview shows the 12 h reserve already works without a separate floor, so I'll leave it empty. I'll close the picker and give the buffer a clearer name.

*Close Base level picker by clicking the Window label*
```
$ ./browse click f2e577
```

*Rename buffer to Outage reserve*
```
$ ./browse type f2e487 "Outage reserve"
```

```
Clicked f2e577.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (101 more lines in actions.jsonl)
```

```
Typed into f2e487.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (92 more lines in actions.jsonl)
```


The buffer is named and set to Reserve with a 12 h window. Submitting it now.

*Submit the buffer configuration*
```
$ ./browse click f2e626
```

```
Clicked f2e626.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e741]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Success" [ref=f2e742]
    - generic [ref=f2e743]:
      - paragraph [ref=f2e745]: Created configuration for Outage reserve.
... (1 more lines in actions.jsonl)
```

*Finish and close the success dialog*
```
$ ./browse click f2e748
```

```
Clicked f2e748.

Page: /config/integrations/integration/haeo
- generic [ref=f2e4]:
  - complementary [ref=f2e5]:
    - generic [ref=f2e7]:
      - generic [ref=f2e8]:
        - generic "Sidebar toggle" [ref=f2e10]:
          - button "Sidebar toggle" [ref=f2e11] [cursor=pointer]
        - generic [ref=f2e14]: Home Assistant
      - generic [ref=f2e15]:
        - generic [ref=f2e17]:
... (390 more lines in actions.jsonl)
```


I added an "Outage reserve" buffer to the Home hub. It is a Reserve with a 12 h window and covers Load, Solar (as generation) and Battery. It now appears in the hub's device list with 6 entities.

I did not verify the buffer's live numbers beyond the preview shown before I submitted.

**Points where I hesitated, was unsure, or may have made a mistake:**

1. **Buffer type.** I chose the Buffer element with the "Reserve: keep energy" kind. The alternative, Headroom, is for empty space for incoming generation, so it did not fit.
2. **Participants.** I added Load under Loads, Solar under Generation and Battery under Batteries. I assumed Solar should count toward the 12 h outage because you said it keeps producing. I could not check whether HAEO counts its output correctly.
3. **Base level.** I left it empty. The only option offered was the battery state-of-charge sensor, and I was unsure what it means as a floor. The preview already showed the 12 h reserve working without it.
4. **Shortfall cost.** I kept the default of 0.05 $/kWh/h. I did not know how strongly this penalises dipping below the reserve, and I did not change it.
5. **Buffer name.** I renamed it from "Buffer" to "Outage reserve". This is only a label.
6. **Preview looked off.** The preview said the reserve needs up to 24% of battery charge, and that with the buffer the battery goes as low as 5%, the same as the plan now. Your battery's state of charge is 12.8%, which is below the roughly 24% needed for 12 hours. The buffer therefore cannot be fully met right now. This is a real concern for you: the battery needs charging, or the reserve size or the load assumptions need checking. I did not change anything to deal with it.
7. **Load size.** I did not check how much power the Load actually draws, so I cannot confirm that 24% is the right figure for a 12-hour outage.

