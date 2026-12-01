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


The pool pump runs continuously at a fixed draw, so it fits HAEO's regular "Load" type rather than "Deferrable load" (which is for loads that can be shifted in time). I'll add it from the Home hub's "Load" button.

*Click Load button to add a load to Home hub*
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


The form asks for a name, a connection, and a forecast. I'll set the name first.

*Set load name to Pool pump*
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


Next is the forecast. The field accepts an entity or a typed value, so I'll enter the constant 0.8 kW and see what it offers.

*Enter 0.8 as forecast value*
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

The picker offers "Fixed value 0.8 kW", which is what I want. I'll select it.

*Select Fixed value 0.8 kW option*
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


The forecast is set to a fixed 0.8 kW. The connection is left on Switchboard (AC), which is the default and fits a pool pump. I'll submit.

*Submit load configuration*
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

*Click Finish on success dialog*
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

*Report task completion summary*
```
$ ./browse done "Added a 'Pool pump' load to the Home hub as a regular Load (not Deferrable), with a fixed forecast of 0.8 kW on the default Switchboard (AC) connection. The HAEO page now lists a Pool pump Load device with 12 entities, and the success dialog confirmed 'Created configuration for Pool pump.'"
```

```
Recorded. You can stop now.
```

I added "Pool pump" to the Home hub as a regular Load, with a fixed forecast of 0.8 kW. HAEO confirmed "Created configuration for Pool pump," and a Pool pump Load device with 12 entities now appears under Home.

Points where I hesitated or was unsure:

- **Load type:** I chose "Load" over "Deferrable load" because the pump runs continuously at a steady draw, so it can't be shifted in time. If you wanted HAEO to be able to schedule it, Deferrable load would be the other option.
- **Connection:** I left the default "Switchboard, AC" connection without checking the wiring. I assumed the pump is on the AC side, which is the usual case.
- **Forecast:** I typed 0.8 and picked the "Fixed value 0.8 kW" suggestion. The unit was shown as kW, which matches your figure, so I did not convert anything.
- **Shedding:** I left the Shedding section untouched. I did not decide whether the pool pump should ever be switched off, since you didn't say.
- **Verification:** I confirmed the device appeared on the integration page, but I did not open the new load's entities to check that the 0.8 kW value is reflected in them.

