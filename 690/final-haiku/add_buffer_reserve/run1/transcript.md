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


The hub has a "Buffer" element type, which sounds like the reserve I need. I'll open its add form to read what it does.

*Open the Buffer element creation form*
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


The Buffer form has a Reserve option, a 12 h window already set, and participant groups for Loads, Generation, and Batteries. I'll set the name, pick Reserve, and add the participants.

*Set buffer name to Outage reserve*
```
$ ./browse type f2e487 "Outage reserve"
```

*Open Loads participants*
```
$ ./browse click f2e532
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
... (67 more lines in actions.jsonl)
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

Load is added to the buffer. Next I'll add Generation (Solar).

*Open Generation participants*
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

*Select Solar as generation participant*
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

Solar is added as generation. Now I'll add the Battery.

*Open Batteries participants*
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

*Select Battery as battery participant*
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


Participants are set: Load, Solar, and Battery. Next is the Base level field, which I need to understand before I fill it in. I'll open its picker to see the options.

*Open Base level picker to see options*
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


The Base level picker only offers a battery state-of-charge sensor, and I don't have a specific reserve percentage. The preview already shows the buffer keeping the battery at 5% through the 12 h window, so I'll leave Base level empty and close the picker.

*Close the Base level dropdown*
```
$ ./browse press Escape
```

```
Pressed Escape.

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


The preview says the buffer would take the battery as low as 5%, the same as the current plan. That doesn't look like the outage protection you asked for, but I'll submit and check the saved result rather than guess further.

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


I created the "Outage reserve" buffer in HAEO. It is set up as a reserve over a 12 h window, with Load, Solar, and Battery as participants. I didn't reopen the saved configuration to check its values, and one thing in the preview needs your attention.

**What's set up**
- Buffer name: Outage reserve
- Kind: Reserve (keep energy)
- Window: 12 h (already the default)
- Loads: Load
- Generation: Solar, so the solar output counts toward the outage
- Batteries: Battery
- Shortfall cost: 0.05 $/kWh/h (default, left unchanged)
- Base level: left empty

**Concern:** The preview said that covering the loads over the window takes up to 24% of battery charge, and that with this buffer the battery would still go as low as 5%, the same as the current plan. So the buffer as configured may not be holding back enough energy for a 12 h outage. Solar probably accounts for the difference in HAEO's model, but a 12 h outage can include night, when solar produces nothing. I can't check this from the preview alone, so please confirm the result in HAEO's forecast or plan before relying on it. The likely fix is to set Base level to a battery reserve value that matches your target, but I didn't know the right number or entity to use.

**Where I hesitated or was unsure**
- I chose the Reserve kind rather than Headroom, because you want energy kept in the battery for an outage.
- I left Base level empty. Its only suggestion was the battery state-of-charge sensor, which is not a reserve target, and I had no percentage or energy figure from you.
- I added Solar as generation because you said it helps during a power cut. I didn't check whether HAEO assumes solar output at night.
- I kept the default 0.05 $/kWh/h shortfall cost without knowing whether it suits you.
- I didn't reopen the saved buffer to confirm every field stuck. The success message and the new "Outage reserve" entry confirm that it was created.

