<!-- doc: JESD209-5C -->
<!-- generation: LPDDR5 -->
<!-- revision: C -->

<!-- page: 142 -->
<!-- section: 12 -->
## 12 AC Timing Parameters
<!-- section: 12.3 -->
## 12.3 AC Timing Parameters
Table 88 - AC Timing Parameters
| Symbol | Parameter | Min | Max | Unit | Notes |
|---|---|---|---|---|---|
| tRFC | Refresh cycle time | 130 | 210 | ns | Note 1 |
| tRCD | ACT to READ/WRITE delay | 18 | 24 | ns | |
Note 1 This is a JEDEC note.
Figure 23 - Read Timing Diagram
![Read Timing Diagram](images/p142_fig01.png)
WCK and DQS behavior for READ command. MR13 controls DBI.

<!-- page: 143 -->
<!-- section: 12.3.1 -->
## 12.3.1 Mode Register Summary
Table 89 - MR13 Definition
| Bit | Name | Description |
|---|---|---|
| OP[7:0] | MR13 | DBI and ODT control |
MRW to MR13 configures DBI and ODT.
