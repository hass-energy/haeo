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

*Click Battery add button*
```
$ ./browse click f2e129
```

```
Clicked f2e129.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (67 more lines in actions.jsonl)
```


I clicked the wrong button: f2e129 is "Buffer", not "Battery". I'll close this dialog without submitting.

*Close the Buffer configuration dialog without saving*
```
$ ./browse click f2e424
```

```
Clicked f2e424.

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
... (314 more lines in actions.jsonl)
```

The Buffer dialog is closed and nothing was saved. Now I'll click the Battery button.

*Click Battery add button*
```
$ ./browse click f2e117
```

```
Clicked f2e117.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (105 more lines in actions.jsonl)
```


The Battery form is open. The Sigenergy battery sits behind the hybrid inverter, so I'll keep the default connection "Inverter, DC". Next I'll find the capacity sensor.

*Open Capacity entity picker*
```
$ ./browse click f2e653
```

```
Clicked f2e653.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (114 more lines in actions.jsonl)
```

*Select Sigen Plant Rated Energy Capacity sensor*
```
$ ./browse click f2e778
```

```
Clicked f2e778.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (118 more lines in actions.jsonl)
```

Capacity is set to the Sigen Plant Rated Energy Capacity sensor. Next is the state of charge sensor.

*Open State of charge entity picker*
```
$ ./browse click f2e659
```

```
Clicked f2e659.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (127 more lines in actions.jsonl)
```

*Select Sigen Plant Battery State of Charge sensor*
```
$ ./browse click f2e804
```

```
Clicked f2e804.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (126 more lines in actions.jsonl)
```


Capacity and state of charge are set. Next is the 5% minimum charge level, so I'll enter it in the Min charge level field.

*Type 5 into Min charge level field*
```
$ ./browse type f2e675 5
```

```
Typed into f2e675.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (133 more lines in actions.jsonl)
```

The suggestion "Fixed value 5 %" is offered, so I'll select it.

*Select Fixed value 5 % for min charge level*
```
$ ./browse click f2e822
```

```
Clicked f2e822.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (134 more lines in actions.jsonl)
```


The minimum is set to 5%. Next is the max charge power, so I'll search for the ESS rated charging sensor.

*Open Max charge power entity picker*
```
$ ./browse click f2e697
```

```
Clicked f2e697.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (337 more lines in actions.jsonl)
```

The ESS Rated Charging Power sensor is in the list, so I'll select it.

*Select Sigen Plant ESS Rated Charging Power sensor*
```
$ ./browse click f2e985
```

```
Clicked f2e985.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (147 more lines in actions.jsonl)
```

Max charge power is set. Next is the max discharge power.

*Open Max discharge power entity picker*
```
$ ./browse click f2e703
```

```
Clicked f2e703.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (350 more lines in actions.jsonl)
```

*Select Sigen Plant ESS Rated Discharging Power sensor*
```
$ ./browse click f2e1317
```

```
Clicked f2e1317.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (160 more lines in actions.jsonl)
```


All the requested fields are filled: capacity, state of charge, 5% minimum, and both power limits. I'll submit the battery.

*Submit the battery configuration*
```
$ ./browse click f2e773
```

```
Clicked f2e773.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e1475]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Success" [ref=f2e1476]
    - generic [ref=f2e1477]:
      - paragraph [ref=f2e1479]: Created configuration for Battery.
... (1 more lines in actions.jsonl)
```

*Click Finish on success dialog*
```
$ ./browse click f2e1482
```

```
Clicked f2e1482.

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


The Sigenergy battery is now in HAEO as "Battery" under the Home hub, and the hub shows a new Battery device with 21 entities.

I set it up this way:
- **Connection:** Inverter, DC (the default). The battery sits behind the hybrid inverter, so I left this unchanged.
- **Capacity:** Sigen Plant Rated Energy Capacity (32.2 kWh).
- **State of charge:** Sigen Plant Battery State of Charge (12.8 %).
- **Min charge level:** fixed 5 %, so the battery is never discharged below 5 %.
- **Max charge power:** Sigen Plant ESS Rated Charging Power (16.8 kW).
- **Max discharge power:** Sigen Plant ESS Rated Discharging Power (19.2 kW).

I left Max charge level, the efficiency, pricing (salvage, charge and discharge costs) and the advanced options at their defaults, since you didn't mention them.

Points where I hesitated or made a mistake:
- **Wrong dialog opened first:** I clicked "Buffer" instead of "Battery" in the first attempt. I closed the Buffer dialog with its Close button without submitting, and the hub's device list shows no Buffer added.
- **Battery name:** I kept the default name "Battery". You didn't specify a name, so you may want to rename it.
- **Min charge level as a fixed value:** I used the suggested "Fixed value 5 %" rather than a sensor. I took that to be the right way to express a fixed floor.
- **Max charge level:** You didn't mention an upper limit, so I left it empty. That means the battery can charge to full, which I assumed was intended.
- **Capacity/SoC units:** The sensors report kWh and %, which HAEO accepted without any conversion. I didn't verify the values in HAEO's own entities after saving.

