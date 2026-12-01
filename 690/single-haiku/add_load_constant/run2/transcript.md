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


The pool pump runs constantly at about 0.8 kW, so I'll add a new Load to the Home hub.

*Click Load button to add a load subentry*
```
$ ./browse click f2e108
```

```
Clicked f2e108.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Load configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (47 more lines in actions.jsonl)
```


The dialog has a Load name field, a connection choice, and a Forecast field that accepts an entity or a value. I'll set the name first.

*Enter Pool pump as the load name*
```
$ ./browse type f2e490 "Pool pump"
```

```
Typed into f2e490.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Load configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (47 more lines in actions.jsonl)
```


The connection is already set to Switchboard, which is where house loads sit. Next I'll open the Forecast picker to see what it offers.

*Open the Forecast entity picker*
```
$ ./browse click f2e534
```

```
Clicked f2e534.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Load configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (250 more lines in actions.jsonl)
```


The list has no pool pump sensor, only solar forecasts and house sensors. The field also accepts a typed value, so I'll try entering 0.8 directly.

*Type 0.8 into the Forecast value field*
```
$ ./browse type f2e534 "0.8"
```

```
Typed into f2e534.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Load configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (54 more lines in actions.jsonl)
```

The picker offers "Fixed value 0.8 kW", which is the constant power I need. I'll select it.

*Select the Fixed value 0.8 kW option*
```
$ ./browse click f2e849
```

```
Clicked f2e849.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e461]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Load configuration" [ref=f2e474]
    - generic [ref=f2e477]:
      - generic [ref=f2e478]:
... (55 more lines in actions.jsonl)
```


The Forecast field now holds the fixed 0.8 kW value. Shedding is optional and I'm leaving it alone. Submitting.

*Submit the load configuration*
```
$ ./browse click f2e543
```

```
Clicked f2e543.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e864]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Success" [ref=f2e865]
    - generic [ref=f2e866]:
      - paragraph [ref=f2e868]: Created configuration for Pool pump.
... (1 more lines in actions.jsonl)
```

*Click Finish on the success dialog*
```
$ ./browse click f2e871
```

```
Clicked f2e871.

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

*Report completion of the Pool pump load setup*
```
$ ./browse done "Added a load named 'Pool pump' to the Home hub. It is connected to the Switchboard (AC) and uses a fixed forecast value of 0.8 kW, which is a constant draw. The new 'Pool pump' device now appears in the Hubs list with 12 entities. Shedding was left at its default."
```

```
Recorded. You can stop now.
```

I added "Pool pump" to the Home hub as a load. It is connected to the Switchboard (AC side) and uses a fixed value of 0.8 kW. The Hubs list now shows a Pool pump device with 12 entities.

Points where I hesitated or was unsure:

- **Constant power vs. forecast:** The dialog has no separate "constant" option. The Forecast field is required and accepts a typed value, so I typed 0.8 and picked "Fixed value 0.8 kW". I believe this gives a constant draw, but I did not check how HAEO uses it.
- **Connection choice:** I kept the default Switchboard (AC) connection. I chose it because house loads sit there, not because I confirmed where the pool pump is wired.
- **Shedding:** I left the optional Shedding section at its default. I did not decide whether the pool pump should be shed-able, since the task did not say.
- **Unit:** The picker showed "kW" next to the value, which matches the 0.8 kW you gave, so I did not change anything.
- **Verification:** I confirmed the success message and the new device in the list. I did not open the Pool pump entities to check their values.

