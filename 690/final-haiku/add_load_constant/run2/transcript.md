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


The "Load" button in the add-element row should create a new load. I'll click it.

*Click Load button to add a new load*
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


The form is open. I'll set the name to "Pool pump" and keep the default Switchboard (AC) connection, since a pool pump is an AC appliance.

*Enter Pool pump as load name*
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

The forecast field accepts an entity or a typed value. I'll type 0.8 there to use it as a constant.

*Focus the forecast field*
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

*Type 0.8 as constant forecast value*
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

The picker offers "Fixed value 0.8 kW". I'll select it.

*Select the fixed value 0.8 kW option*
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


The forecast is now set to a fixed 0.8 kW. Shedding is optional and the pump runs continuously, so I'll leave it alone and submit.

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

*Click Finish on success dialog*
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


*Report completion of the pool pump load setup*
```
$ ./browse done "Added a load named 'Pool pump' to the Home hub. It uses the Switchboard (AC) connection and a fixed forecast of 0.8 kW, with shedding left at its default. The success dialog confirmed it, and it now shows as a Load device with 12 entities under Home."
```

```
Recorded. You can stop now.
```

I added "Pool pump" as a load in the Home hub. HAEO confirmed it with "Created configuration for Pool pump", and it now appears under Home as a Load device with 12 entities.

Settings:
- **Name:** Pool pump
- **Connection:** Switchboard, AC (the default)
- **Forecast:** Fixed value 0.8 kW, chosen from the picker's "Fixed value" option. This is how I made the constant draw, since the pump runs all the time.
- **Shedding:** left at its default.

Points where I hesitated or was unsure:
- **Connection type:** I kept the default Switchboard (AC) because a pool pump is a mains AC appliance. I didn't check how your pump is wired, so if it sits on a different branch, that choice may need changing.
- **Forecast as a constant:** I used the picker's "Fixed value" entry rather than a sensor, because you described the load as constant. I did not check whether HAEO handles a fixed value differently from a forecast sensor.
- **Shedding:** I didn't change it. I assumed a pump that runs continuously needs no shedding setting, but I didn't read the section's help text to confirm.
- **Verification:** I confirmed the load exists in the device list. I did not check its values or the optimizer's output.

