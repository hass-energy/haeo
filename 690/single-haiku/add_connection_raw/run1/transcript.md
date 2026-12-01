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
... (362 more lines in actions.jsonl)
```

I'll open the "Connection" element type to add the connection.

*Click the Connection button to add a connection*
```
$ ./browse click f2e126
```

```
Clicked f2e126.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (22 more lines in actions.jsonl)
```


The source is already Inverter and the target is Switchboard. The 10 kW limit probably goes in a segment, so I'll check the segment options.

*Open the add segment option*
```
$ ./browse click f2e516
```

```
Clicked f2e516.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (26 more lines in actions.jsonl)
```

*Choose the Limit segment*
```
$ ./browse click f2e528
```

```
Clicked f2e528.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (34 more lines in actions.jsonl)
```


A Limit segment was added with a field that accepts an entity or a value. I'll enter the value 10 and check how it is interpreted.

*Enter 10 in the limit field*
```
$ ./browse type f2e563 10
```

```
Typed into f2e563.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (41 more lines in actions.jsonl)
```

The dropdown offers "Fixed value 10 kW", which matches the cable rating. I'll select it.

*Select the fixed value 10 kW option*
```
$ ./browse click f2e572
```

```
Clicked f2e572.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (42 more lines in actions.jsonl)
```


The limit is set to 10 kW. The connection name is still the default "Connection", so I'll give it a descriptive name.

*Rename connection to Inverter to Switchboard*
```
$ ./browse type f2e505 "Inverter to Switchboard"
```

```
Typed into f2e505.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (42 more lines in actions.jsonl)
```


The form now has source Inverter, target Switchboard, and a 10 kW limit segment. I'll submit it.

*Submit the connection form*
```
$ ./browse click f2e525
```

```
Clicked f2e525.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e587]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Success" [ref=f2e588]
    - generic [ref=f2e589]:
      - paragraph [ref=f2e591]: Created configuration for Inverter to Switchboard.
... (1 more lines in actions.jsonl)
```

*Close the success dialog*
```
$ ./browse click f2e594
```

```
Clicked f2e594.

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

*Finish with summary of the created connection*
```
$ ./browse done "Added a connection named 'Inverter to Switchboard' to the Home HAEO hub. Source is Inverter, target is Switchboard, with one Limit segment set to a fixed value of 10 kW. The new connection appears in the hub's device list with 2 entities."
```

```
Recorded. You can stop now.
```

I added the connection "Inverter to Switchboard" to the Home hub. It runs from Inverter to Switchboard, with one Limit segment set to a fixed value of 10 kW. HAEO confirmed the creation, and the new connection shows up in the hub's device list with 2 entities.

Points where I hesitated or was unsure:

- **Connection name:** The task didn't name the connection, so I renamed it from the default "Connection" to "Inverter to Switchboard" so it is easy to identify.
- **Limit type:** The limit field offered an entity search or a typed value. I chose the "Fixed value 10 kW" option instead of a sensor, because the cable rating is a constant. The dropdown showed the unit as kW, which matches the rating.
- **Direction:** The help text says a connection is one-way. I left it as Inverter to Switchboard only, which matches the request. If you also need power to flow back, that would need a second connection with the endpoints swapped, and I did not add one.
- **Verification:** I checked the success message and the device count (7 → 8 devices, 60 → 62 entities). I did not open the new connection's settings afterwards to confirm the 10 kW value was saved.

