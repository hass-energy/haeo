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


The Home hub has a "Buffer" element type, which looks like the right place for a reserve. I'll open it to read what it does.

*Click Buffer element button*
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


The dialog is a Buffer with Reserve kind and a 12 h window already set. I'll give it a clear name, then go through the participant sections.

*Set buffer name to Outage reserve*
```
$ ./browse type f2e487 "Outage reserve"
```

*Open Loads participant section*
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

*Select Load as a buffer load participant*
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

Load is added as a participant. Next I'll add Generation (the solar) and then Batteries.

*Open Generation participant picker*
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

*Open Batteries participant picker*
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

*Select Battery as a buffer battery participant*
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


Participants are set: Load, Solar and Battery. Before I set the Base level, I'll open the "What it would do" explanation to confirm what the value means.

*Expand the What it would do explanation*
```
$ ./browse click f2e620
```

```
Clicked f2e620.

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


The preview shows the buffer's effect on the battery. Next I'll look at the Base level options.

*Open Base level input to see options*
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


The Base level field takes an entity or a fixed number, and the only suggestion is the live battery state-of-charge sensor. That is a current reading, not a reserve floor, so I won't use it. The preview already computes the 12 h load requirement from the participants, so I'll leave Base level empty. I'll close the suggestion list and check the dialog is still open.

*Close the Base level suggestion list*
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


The Shortfall cost defaults to 0.05 $/kWh/h. The preview says the battery still drops to 5% with this buffer, which would mean the reserve isn't being enforced. I'll test a higher shortfall cost and see whether the preview changes.

*Enter a higher shortfall cost to test the preview*
```
$ ./browse type f2e619 "1"
```

```
Typed into f2e619.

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
... (99 more lines in actions.jsonl)
```

*Select Fixed value 1 $/kWh/h for shortfall cost*
```
$ ./browse click f2e743
```

```
Clicked f2e743.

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


The preview text did not change with the higher shortfall cost, so I can't confirm the effect from here. I'll keep the 1 $/kWh/h shortfall cost, since it makes falling below the reserve more costly, and I'll report it as a judgment call. Submitting the buffer now.

*Submit the buffer configuration*
```
$ ./browse click f2e626
```

```
Clicked f2e626.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e751]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Success" [ref=f2e752]
    - generic [ref=f2e753]:
      - paragraph [ref=f2e755]: Created configuration for Outage reserve.
... (1 more lines in actions.jsonl)
```

*Click Finish on success dialog*
```
$ ./browse click f2e758
```

```
Clicked f2e758.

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


*Finish with summary of the buffer setup*
```
$ ./browse done "Added a Buffer named 'Outage reserve' to the Home hub: Reserve kind, 12 h window (fixed), participants Load, Solar (generation) and Battery, shortfall cost 1 \$/kWh/h, base level left empty. HAEO confirmed 'Created configuration for Outage reserve'. Caveat: the preview still said the battery could fall to 5% with this buffer, the same as now, and it did not change when I raised shortfall cost, so the reserve may not be fully enforced yet. Check the buffer's preview and the battery's minimum before relying on it for a 12 h outage."
```

```
Recorded. You can stop now.
```

I added a Buffer called "Outage reserve" to the Home hub. HAEO confirmed "Created configuration for Outage reserve." I have not confirmed that it keeps enough charge for a 12-hour outage, because the preview did not show that.

**What I set:**
- **Kind:** Reserve (keep energy), which was already selected.
- **Window:** 12 h, the fixed value that was already there.
- **Participants:**
  - Loads: Load, so the house load is covered.
  - Generation: Solar, since it keeps producing during a cut.
  - Batteries: Battery, which holds the reserve.
- **Shortfall cost:** changed from 0.05 to 1 $/kWh/h. This is a judgement call to make falling below the reserve cost more.
- **Base level:** left empty. The only suggestion was the live battery state-of-charge sensor, which is a current reading rather than a floor.

**Concern:** the preview said that with this buffer the battery could still drop as low as 5%, the same as the current plan. Setting the shortfall cost to 1 did not change that text. The current battery reading is 12.8%, so the reserve may not be reachable until the battery charges. Please check the buffer's preview and the battery's minimum before relying on this for a 12-hour cut.

Points where I hesitated or was unsure:
- I raised the shortfall cost to 1 $/kWh/h without knowing what HAEO does with it. I can't say whether 1 is the right value.
- I left Base level empty. I didn't check whether HAEO needs a value there to enforce the reserve.
- I did not reopen the saved buffer to confirm its settings. I relied on the success message and the entities that appeared afterwards.
- I did not check whether the solar participation is correct for a power cut, since I don't know how HAEO models solar during an outage.

