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
... (324 more lines in actions.jsonl)
```

Let me add a Battery element to the Home hub, starting with the "Battery" button.

*Click the Battery button to add a battery*
```
$ ./browse click f2e117
```

```
Clicked f2e117.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (107 more lines in actions.jsonl)
```


The battery is connected through the inverter, so the default "Inverter" connection fits. I'll keep the default name and start with the capacity sensor.

*Open the Capacity entity picker*
```
$ ./browse click f2e501
```

```
Clicked f2e501.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (116 more lines in actions.jsonl)
```

*Select Sigen Plant Rated Energy Capacity for Capacity*
```
$ ./browse click f2e626
```

```
Clicked f2e626.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (120 more lines in actions.jsonl)
```

Capacity is set. Next, the State of charge sensor.

*Open the State of charge entity picker*
```
$ ./browse click f2e507
```

```
Clicked f2e507.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (129 more lines in actions.jsonl)
```

*Select Sigen Plant Battery State of Charge*
```
$ ./browse click f2e652
```

```
Clicked f2e652.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (128 more lines in actions.jsonl)
```


Storage is set. Next, the minimum charge level, which should be 5%.

*Open the Min charge level picker*
```
$ ./browse click f2e523
```

```
Clicked f2e523.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (137 more lines in actions.jsonl)
```


The picker offers only the state-of-charge sensor, but the field also accepts a typed value. I'll enter 5 directly.

*Type 5 into the Min charge level field*
```
$ ./browse type f2e523 5
```

```
Typed into f2e523.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (135 more lines in actions.jsonl)
```

The listbox offers "Fixed value 5 %", so I'll pick that option.

*Select Fixed value 5 % for Min charge level*
```
$ ./browse click f2e678
```

```
Clicked f2e678.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (136 more lines in actions.jsonl)
```

Min charge level is set to 5%. Now the max charge power sensor.

*Open the Max charge power picker*
```
$ ./browse click f2e545
```

```
Clicked f2e545.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (339 more lines in actions.jsonl)
```

The "ESS Rated Charging Power" sensor is listed here, so I'll select it for max charge power.

*Select Sigen Plant ESS Rated Charging Power*
```
$ ./browse click f2e841
```

```
Clicked f2e841.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (149 more lines in actions.jsonl)
```

Max charge power is set. Now the max discharge power, using the ESS rated discharging power sensor.

*Open the Max discharge power picker*
```
$ ./browse click f2e551
```

```
Clicked f2e551.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (352 more lines in actions.jsonl)
```

*Select Sigen Plant ESS Rated Discharging Power*
```
$ ./browse click f2e1167
```

```
Clicked f2e1167.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e433]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e446]
    - generic [ref=f2e449]:
      - generic [ref=f2e450]:
... (162 more lines in actions.jsonl)
```


All required fields are filled: capacity, state of charge, 5% minimum, and both power limits. The other fields are optional and I'll leave them at their defaults. Submitting now.

*Submit the battery configuration*
```
$ ./browse click f2e621
```

```
Clicked f2e621.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e1331]:
  - generic [ref=f2e434]:
    - banner [ref=f2e436]:
      - generic [ref=f2e437]:
        - generic "Close" [ref=f2e440]:
          - button "Close" [ref=f2e441] [cursor=pointer]
        - generic "Success" [ref=f2e1332]
    - generic [ref=f2e1333]:
      - paragraph [ref=f2e1335]: Created configuration for Battery.
... (1 more lines in actions.jsonl)
```

*Click Finish on the success dialog*
```
$ ./browse click f2e1338
```

```
Clicked f2e1338.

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
... (402 more lines in actions.jsonl)
```


I added the Sigenergy battery to the Home hub in HAEO. The dialog reported "Created configuration for Battery", and a Battery device with 21 entities now appears under Home.

Settings:
- **Name:** Battery (default).
- **Connection:** Inverter (default), since the battery sits behind the inverter.
- **Capacity:** Sigen Plant Rated Energy Capacity (32.2 kWh).
- **State of charge:** Sigen Plant Battery State of Charge.
- **Min charge level:** 5%.
- **Max charge power:** Sigen Plant ESS Rated Charging Power (16.8 kW).
- **Max discharge power:** Sigen Plant ESS Rated Discharging Power (19.2 kW).

I did not reopen the saved battery to check each value after submitting.

Points where I hesitated or was unsure:
- **Connection choice:** I kept the default "Inverter, DC" without confirming how your Sigenergy battery is wired. If it is AC-coupled, a different option may be correct.
- **Min charge level:** The picker only offered the state-of-charge sensor, so I typed 5 and chose the "Fixed value 5 %" option. I did not verify that the stored value is 5% and not a different unit.
- **Max charge level:** I left it blank because you did not mention it, so HAEO's default applies.
- **Battery name:** I kept "Battery" rather than something like "Sigen Battery".
- **Pricing and efficiency:** I left the charge cost, discharge cost, salvage value and efficiency sections at their defaults.
- **Verification:** I did not reopen the saved battery to confirm each value after submitting.

