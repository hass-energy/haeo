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


The hub has a "Connection" button in the add-element row. I'll use that to add a new connection.

*Click Connection button to add a connection*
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


The source is already Inverter and the target is Switchboard. The 10 kW limit should go in a segment, so I'll open the segment options.

*Click Add a segment here*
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

*Choose Limit segment type*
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


A Limit segment appeared with a value field. I'll click into it to see what units it expects.

*Focus the Limit value field*
```
$ ./browse click f2e563
```

```
Clicked f2e563.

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
... (237 more lines in actions.jsonl)
```


The entity list shows power sensors in kW, so the limit field expects kW. I'll enter 10 as a constant value.

*Type 10 into Limit value field*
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

The picker offers "Fixed value 10 kW", so I'll select that option.

*Select Fixed value 10 kW option*
```
$ ./browse click f2e873
```

```
Clicked f2e873.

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


The limit is set to 10 kW. I'll rename the connection from the generic "Connection" to something that says what it is.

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

*Submit the connection*
```
$ ./browse click f2e525
```

```
Clicked f2e525.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e888]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Success" [ref=f2e889]
    - generic [ref=f2e890]:
      - paragraph [ref=f2e892]: Created configuration for Inverter to Switchboard.
... (1 more lines in actions.jsonl)
```

*Click Finish on success dialog*
```
$ ./browse click f2e895
```

```
Clicked f2e895.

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


I added the connection "Inverter to Switchboard" to the Home hub. It runs from Inverter (source) to Switchboard (target) and has a Limit segment set to a fixed 10 kW. HAEO confirmed the creation, and the hub now lists "Inverter to Switchboard" with 2 entities.

Where I hesitated or was unsure:

- **Units:** The limit field offered "Fixed value 10 kW", and the other power sensors shown were in kW, so I took 10 as kW. I didn't check the stored value after saving.
- **Direction:** HAEO describes a connection as one-way. The 10 kW cap therefore applies only to power flowing from the inverter to the switchboard. The help text says the reverse direction needs a second connection with the endpoints swapped. I didn't add one, since you asked only for the inverter-to-switchboard cable.
- **Name:** The dialog defaulted to "Connection". I renamed it to "Inverter to Switchboard" so it's clear what it represents. That name is my choice, not something you specified.
- **Segment choice:** I picked the Limit segment because the cable rating is a power cap. I did not look at the Price or Efficiency options.

