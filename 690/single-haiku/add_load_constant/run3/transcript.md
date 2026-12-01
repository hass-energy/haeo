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


The "Load" button in the Add section is the one for a load element. I'll click it.

*Click the Load button to add a new load*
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


The load form is open. I'll set the name to "Pool pump".

*Type Pool pump into the load name field*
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


The name is set and Switchboard (AC) is the right connection for a pool pump. The forecast field accepts an entity or a fixed value, so I'll enter 0.8 for the constant draw.

*Enter 0.8 in the forecast field*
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

The picker offers "Fixed value 0.8 kW", which is what I want. Selecting it.

*Select the Fixed value 0.8 kW option*
```
$ ./browse click f2e548
```

```
Clicked f2e548.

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


The forecast is set to a fixed 0.8 kW. Shedding isn't part of the request, so I'll leave it at its default and submit.

*Submit the load configuration*
```
$ ./browse click f2e543
```

```
Clicked f2e543.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e563]:
  - generic [ref=f2e462]:
    - banner [ref=f2e464]:
      - generic [ref=f2e465]:
        - generic "Close" [ref=f2e468]:
          - button "Close" [ref=f2e469] [cursor=pointer]
        - generic "Success" [ref=f2e564]
    - generic [ref=f2e565]:
      - paragraph [ref=f2e567]: Created configuration for Pool pump.
... (1 more lines in actions.jsonl)
```

*Click Finish to close the success dialog*
```
$ ./browse click f2e570
```

```
Clicked f2e570.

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

*Finish with a summary of the added load*
```
$ ./browse done "Added a load named 'Pool pump' to the Home hub. It is connected to the Switchboard (AC) with a fixed forecast of 0.8 kW, which models the constant draw. The new 'Pool pump' load now appears in the Hubs list with 12 entities, and the success dialog confirmed 'Created configuration for Pool pump.'"
```

```
Recorded. You can stop now.
```

I added "Pool pump" to the Home hub as a load with a fixed 0.8 kW forecast, connected to the Switchboard (AC). The success dialog said "Created configuration for Pool pump.", and it now shows in the Hubs list with 12 entities.

Points where I hesitated or was unsure:

- **Connection choice:** I kept the default, Switchboard (AC), since a pool pump is an AC load. The other option was Inverter (DC), which I did not pick because the pump is not on the battery or solar side.
- **Fixed value vs. sensor:** The forecast field accepts either an entity or a fixed value. I used the "Fixed value 0.8 kW" option because you gave a steady draw and I saw no power sensor for the pump. If you have a measured power sensor for it, that would be more accurate.
- **Shedding:** I left the Shedding section at its default. You didn't mention whether the pump can be switched off to save energy, so I did not change it.
- **Verification:** I did not open the new load's settings afterwards to confirm the 0.8 kW value saved. I relied on the success message and the new entity count.

