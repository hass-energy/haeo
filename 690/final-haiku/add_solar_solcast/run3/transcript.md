# Transcript

*Show current page accessibility tree*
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
... (312 more lines in actions.jsonl)
```

*Click Solar button to add a solar element*
```
$ ./browse click f2e114
```

```
Clicked f2e114.

Page: /config/integrations/integration/haeo
- alertdialog "Solar configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Solar configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (39 more lines in actions.jsonl)
```


The panels feed the inverter, so "Inverter, DC" is the right connection. I'll keep the default name "Solar" and look for the Solcast forecast sensors.

*Open the forecast entity picker*
```
$ ./browse click f2e485
```

*Search forecast picker for Solcast entities*
```
$ ./browse type f2e485 solcast
```

```
Clicked f2e485.

Page: /config/integrations/integration/haeo
- alertdialog "Solar configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Solar configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (92 more lines in actions.jsonl)
```

```
Typed into f2e485.

Page: /config/integrations/integration/haeo
- alertdialog "Solar configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Solar configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (57 more lines in actions.jsonl)
```


The picker lists exactly the three Solcast forecast sensors (today, tomorrow, day 3), so I'll use "Add all 3".

*Add all three Solcast forecast sensors*
```
$ ./browse click f2e562
```

```
Clicked f2e562.

Page: /config/integrations/integration/haeo
- alertdialog "Solar configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Solar configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (60 more lines in actions.jsonl)
```

All three forecasts are attached and the combined preview shows a sensible curve. Submitting now.

*Submit the solar configuration*
```
$ ./browse click f2e494
```

```
Clicked f2e494.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e601]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Success" [ref=f2e602]
    - generic [ref=f2e603]:
      - paragraph [ref=f2e605]: Created configuration for Solar.
... (1 more lines in actions.jsonl)
```

*Close the success dialog*
```
$ ./browse click f2e608
```

```
Clicked f2e608.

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
... (352 more lines in actions.jsonl)
```


*Report that the solar element was added*
```
$ ./browse done "Added a Solar element to the Home HAEO hub: name 'Solar', connected to the Inverter (DC), with the three Solcast PV forecast sensors (sensor.solcast_pv_forecast_forecast_today, _tomorrow, _forecast_day_3). The Solar device now appears under Home with 4 entities, and the combined forecast preview showed 0 to 23.2 kW over 72 hours."
```

```
Recorded. You can stop now.
```

I added the solar array to your Home HAEO hub and confirmed it saved. The Solar device now appears under Home with 4 entities.

- **Name:** Solar (the default).
- **Connection:** Inverter, DC. The panels feed the inverter, so I chose this over Switchboard, AC.
- **Forecast:** the three Solcast sensors, `sensor.solcast_pv_forecast_forecast_today`, `_forecast_tomorrow` and `_forecast_day_3`. I used "Add all 3" in the picker, which only offered those three Solcast sensors.
- **Check:** the combined forecast preview showed 0 to 23.2 kW over the next 72 hours.

Where I hesitated or might have gone wrong:
- **Connection choice:** I picked "Inverter, DC" from the labels alone. I haven't verified this against your actual wiring, so if your array sits behind a separate AC-coupled inverter, it should be Switchboard, AC instead.
- **Name:** I left the default "Solar" without considering whether you wanted a more specific name, such as "Rooftop Solar".
- **Curtailment:** I left this section collapsed. I didn't check whether it needs setting for your system.
- **Solcast sensors:** I took the Solcast entities as the right ones from the picker and didn't cross-check them against any other source.

