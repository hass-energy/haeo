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
... (324 more lines in actions.jsonl)
```


*Click Battery to add a battery element*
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


*Open the capacity entity picker*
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

*Select Sigen Plant Rated Energy Capacity for capacity*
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

Capacity is set. Next, the state of charge sensor.

*Open the state of charge entity picker*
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


Capacity and state of charge are set. Now the minimum charge level: 5%.

*Open the minimum charge level field*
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

*Type 5 into minimum charge level*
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

*Choose Fixed value 5 % for min charge level*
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

Minimum charge is set to 5%. Now the max charge power sensor.

*Open the max charge power picker*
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

Max charge power is set to the ESS rated charging sensor. Now the max discharge power.

*Open the max discharge power picker*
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


All the fields you specified are set. I'm leaving the pricing and efficiency defaults alone, since you didn't mention them. Submitting now.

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


The Sigen battery is now added to HAEO under the Home hub, and the Battery device appears with 21 entities.

I set these fields in the Battery configuration:
- **Name:** "Battery" (default, left as is)
- **Connection:** Inverter, DC (default, left as is)
- **Capacity:** Sigen Plant Rated Energy Capacity (32.2 kWh)
- **State of charge:** Sigen Plant Battery State of Charge (12.8 %)
- **Min charge level:** 5 % (fixed value)
- **Max charge power:** Sigen Plant ESS Rated Charging Power (16.8 kW)
- **Max discharge power:** Sigen Plant ESS Rated Discharging Power (19.2 kW)

I did not open the battery device's entities to check their values afterwards.

Points where I hesitated or was unsure:
- **Connection:** I kept the default "Inverter, DC" because the battery is behind the inverter. I did not confirm that this matches how your Sigen system is wired.
- **Min charge level:** I entered 5 as a fixed value in the "Min charge level" field, which I took to be HAEO's lower state-of-charge limit. I did not check the help text, so I can't be certain it means the same thing as "never discharge below 5%".
- **Max charge level:** I left it empty, since you didn't mention it.
- **Pricing and efficiency:** I left the defaults, including charge cost of -0.001 $/kWh and discharge cost of 0 $/kWh, because you didn't mention them.
- **Name:** I kept "Battery" rather than a more specific name such as "Sigen Battery".
- **Side effect:** A "Policies" device with 4 entities appeared under HAEO after I submitted. I did not create it on purpose and did not investigate why it appeared.

