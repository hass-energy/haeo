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
... (312 more lines in actions.jsonl)
```

The HAEO hub page is open. I'll click "Battery" under "Add hub" to start adding a battery element.

*Click Battery button to add battery element*
```
$ ./browse click f2e117
```

```
Clicked f2e117.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (105 more lines in actions.jsonl)
```


The battery is behind the inverter, so the default "Inverter, DC" connection is right. Next I'll find the capacity sensor.

*Open the Capacity entity picker*
```
$ ./browse click f2e485
```

```
Clicked f2e485.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (114 more lines in actions.jsonl)
```

*Select Sigen Plant Rated Energy Capacity for capacity*
```
$ ./browse click f2e610
```

```
Clicked f2e610.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (118 more lines in actions.jsonl)
```

Capacity is set to 32.2 kWh. Now the state of charge sensor.

*Open the State of charge entity picker*
```
$ ./browse click f2e491
```

```
Clicked f2e491.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (127 more lines in actions.jsonl)
```

*Select Sigen Plant Battery State of Charge sensor*
```
$ ./browse click f2e636
```

```
Clicked f2e636.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (126 more lines in actions.jsonl)
```


Storage is set. Next is the 5% minimum charge level, so I'll open that field.

*Open the Min charge level field*
```
$ ./browse click f2e507
```

```
Clicked f2e507.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (135 more lines in actions.jsonl)
```


The picker only lists the State of charge sensor, so I'll enter 5 as a fixed value.

*Type 5 into Min charge level field*
```
$ ./browse type f2e507 5
```

```
Typed into f2e507.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (133 more lines in actions.jsonl)
```

*Select Fixed value 5 % for min charge level*
```
$ ./browse click f2e666
```

```
Clicked f2e666.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (134 more lines in actions.jsonl)
```


Minimum charge is set to 5%. Next, the charge power sensor.

*Open the Max charge power picker*
```
$ ./browse click f2e529
```

```
Clicked f2e529.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (337 more lines in actions.jsonl)
```

*Select ESS Rated Charging Power for max charge power*
```
$ ./browse click f2e825
```

```
Clicked f2e825.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (147 more lines in actions.jsonl)
```

Max charge power is set to 16.8 kW. Now the discharge power sensor.

*Open the Max discharge power picker*
```
$ ./browse click f2e535
```

```
Clicked f2e535.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (350 more lines in actions.jsonl)
```

*Select ESS Rated Discharging Power for max discharge power*
```
$ ./browse click f2e1151
```

```
Clicked f2e1151.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (160 more lines in actions.jsonl)
```


All the required fields and the 5% minimum are set. I'll submit the battery.

*Submit the battery configuration*
```
$ ./browse click f2e605
```

```
Clicked f2e605.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e1315]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Success" [ref=f2e1316]
    - generic [ref=f2e1317]:
      - paragraph [ref=f2e1319]: Created configuration for Battery.
... (1 more lines in actions.jsonl)
```

*Click Finish on the success dialog*
```
$ ./browse click f2e1322
```

```
Clicked f2e1322.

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


The Sigenergy battery is now added to your Home hub as a "Battery" device with 21 entities.

I set these values in the battery dialog:
- **Connection:** Inverter, DC (the default). The battery sits behind the Sigen inverter.
- **Capacity:** Sigen Plant Rated Energy Capacity (32.2 kWh).
- **State of charge:** Sigen Plant Battery State of Charge (currently 12.8%).
- **Min charge level:** 5%, entered as a fixed value.
- **Max charge power:** Sigen Plant ESS Rated Charging Power (16.8 kW).
- **Max discharge power:** Sigen Plant ESS Rated Discharging Power (19.2 kW).

I did not open the Advanced or Battery efficiency sections, and I did not re-open the saved battery to check its stored values.

Points where I hesitated or was unsure:
- **Min charge level:** The field only offered entities, so I typed 5 and chose the "Fixed value 5 %" option. I assumed that field takes a percentage, and the dropdown showed "%", so I believe it is right.
- **Battery name:** I left it as the default "Battery" rather than something like "Sigenergy Battery".
- **Max charge level:** I left it blank because you did not mention an upper limit, so HAEO's default applies.
- **Policies device:** After submitting, a "Policies" hub entry appeared with 4 entities. I did not create it on purpose, and I am not sure whether HAEO created it automatically alongside the battery or it was already there but not shown before.

