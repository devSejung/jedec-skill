

{170}------------------------------------------------

# **4.19 Refresh command Cont'd)**

![](_page_170_Figure_2.jpeg)

**Figure 74 — Postponing Refresh Commands (Example)**

![](_page_170_Figure_4.jpeg)

**Figure 75 — Pulling-in Refresh Commands (Example)**

{171}------------------------------------------------

# **4.19.1 Burst Read Operation followed by Per Bank Refresh**

The Per Bank Refresh command can be issued after tRTP + tRPpb from Read command ([Figure 76\)](#page-171-0).

![](_page_171_Figure_3.jpeg)

**Figure 76 — Burst Read Operation followed by Per Bank Refresh**

<span id="page-171-0"></span>The Per Bank Refresh command can be issued after tRC from Read with Auto Precharge command [\(Figure 77\)](#page-171-1).

![](_page_171_Figure_8.jpeg)

3. tRC needs to be satisfied prior to issuing subsequent Per Bank Refresh command.

**Figure 77 — Burst Read with Auto-Precharge Operation followed by Per Bank Refresh**

 <sup>4.</sup> DES commands are shown for ease of illustration; other commands may be valid at these times.

<span id="page-171-1"></span> <sup>4.</sup> DES commands are shown for ease of illustration; other commands may be valid at these times.

{172}------------------------------------------------

#### **4.19.2 Refresh Requirement**

The requirements are provided in [Table 118](#page-172-0) and [Table 119](#page-172-1).

**Table 118 — Refresh Requirement Parameters per Die for Dual Channel SDRAM Devices** 

<span id="page-172-0"></span>

| Refresh Requirements                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |       | Symbol      | 2Gb                | 4Gb | 6Gb          | 8Gb | 12Gb | 16Gb |      | 24Gb 32Gb Units |    |
|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------|-------------|--------------------|-----|--------------|-----|------|------|------|-----------------|----|
| Density per Channel                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |       | 1Gb         | 2Gb                | 3Gb | 4Gb          | 6Gb | 8Gb  | 12Gb | 16Gb |                 |    |
| Number of banks per channel                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |       |             | 8                  |     |              |     |      |      |      |                 |    |
| Refresh Window (tREFW)<br>(1x Refresh)3,4                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |       | tREFW       | 32                 |     |              |     |      |      |      |                 |    |
| Required Number of REFRESH<br>Commands in a tREFW window                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |       | R           | 8192               |     |              |     |      |      |      |                 | -  |
| Average Refresh                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | REFAB | tREFI       | r<br>3.904         |     |              |     |      |      |      |                 | µs |
| Interval<br>(1x Refresh)3                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | REFPB | tREFIpb     | o<br>t<br>488<br>c |     |              |     |      |      |      |                 | ns |
| Refresh Cycle Time (All Banks)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |       | tRFCab      | 130                | 130 | 180          | 180 | 280  | 380  |      |                 | ns |
| Refresh Cycle Time (Per Bank)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |       | tRFCpb      | 60                 | 60  | 90           | 90  | u    | 140  | 190  |                 | ns |
| Per-bank Refresh to Per-bank<br>Refresh different bank Time                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |       | tpbR2pbR    | 60                 | 60  | d<br>n<br>90 |     |      |      |      |                 | ns |
| o<br>NOTE 1<br>Refresh for each channel is independent of the other channel on the die, or other channels in a package. Power delivery in<br>c<br>the user's system should be verified to make sure the DC operating conditions are maintained when multiple channels are<br>i<br>refreshed simultaneously.<br>m<br>NOTE 2<br>Self Refresh abort feature is available for higher density devices starting with12 Gb dual channel device and 6 Gb single<br>channel device and tXSR_abort(min) is defined as tRFCpb + 17.5ns.<br>e<br>NOTE 3<br>1x refersh rate (tREFW=32ms) is supported at all temperatures at or below 85°C Tcase. If MR4 OP[2:0] indicates a refresh<br>S<br>rate of greater than 1x is supported, tREFW can be extended.<br>NOTE 4<br>Refer to MR4 OP[2:0] for detailed Refresh Rate and its multipliers.<br>g |       |             |                    |     |              |     |      |      |      |                 |    |
| n<br>Table 119 — Refresh Requirement Parameters per die for Single Channel SDRAM devices                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |       |             |                    |     |              |     |      |      |      |                 |    |
| s<br>Refresh Requirements                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |       | u<br>Symbol | 1Gb                | 2Gb | 3Gb          | 4Gb | 6Gb  | 8Gb  |      | 12Gb 16Gb Units |    |
| Density per Channel                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | m     |             | 1Gb                | 2Gb | 3Gb          | 4Gb | 6Gb  | 8Gb  | 12Gb | 16Gb            |    |
| a<br>Number of banks per channel                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |       | 8           | 8<br>8             |     |              |     |      |      |      |                 |    |
| S<br>Refresh Window (tREFW)<br>(1x Refresh)2,3                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |       | tREFW       | 32<br>32<br>32     |     |              |     |      |      |      |                 |    |

NOTE 1 Refresh for each channel is independent of the other channel on the die, or other channels in a package. Power delivery in the user's system should be verified to make sure the DC operating conditions are maintained when multiple channels are refreshed simultaneously.

**Table 119 — Refresh Requirement Parameters per die for Single Channel SDRAM devices** 

<span id="page-172-1"></span>

| Refresh Requirements                                        |       | Symbol   | 1Gb   | 2Gb            | 3Gb | 4Gb | 6Gb | 8Gb |      | 12Gb 16Gb Units |    |
|-------------------------------------------------------------|-------|----------|-------|----------------|-----|-----|-----|-----|------|-----------------|----|
| Density per Channel                                         |       |          | 1Gb   | 2Gb            | 3Gb | 4Gb | 6Gb | 8Gb | 12Gb | 16Gb            |    |
| Number of banks per channel                                 |       |          | 8     | 8<br>8         |     |     |     |     |      |                 |    |
| Refresh Window (tREFW)<br>(1x Refresh)2,3                   |       | tREFW    | 32    | 32             |     |     |     |     | 32   |                 |    |
| Required Number of REFRESH<br>Commands in a tREFW window    |       | R        | 8192  | 8192           |     |     |     |     | 8192 |                 | -  |
| Average Refresh                                             | REFAB | tREFI    | 3.904 | 3.904<br>3.904 |     |     |     |     |      | µs              |    |
| Interval<br>(1x Refresh)2                                   | REFPB | tREFIpb  | 488   | 488            |     |     |     | 488 |      | ns              |    |
| Refresh Cycle Time (All Banks)                              |       | tRFCab   | 130   | 130            | 180 | 180 |     | 280 | 380  |                 | ns |
| Refresh Cycle Time (Per Bank)<br>tRFCpb                     |       | 60       | 60    | 90             | 90  |     | 140 | 190 |      | ns              |    |
| Per-bank Refresh to Per-bank<br>Refresh different bank Time |       | tpbR2pbR |       | 60<br>90       |     |     |     |     |      | ns              |    |

NOTE 1 Self Refresh abort feature is available for higher density devices starting with12 Gb dual channel device and 6 Gb single channel device and tXSR\_abort(min) is defined as tRFCpb + 17.5ns.

NOTE 3 Refer to MR4 OP[2:0] for detailed Refresh Rate and its multipliers.

NOTE 2 Self Refresh abort feature is available for higher density devices starting with12 Gb dual channel device and 6 Gb single channel device and tXSR\_abort(min) is defined as tRFCpb + 17.5ns.

NOTE 3 1x refersh rate (tREFW=32ms) is supported at all temperatures at or below 85°C Tcase. If MR4 OP[2:0] indicates a refresh rate of greater than 1x is supported, tREFW can be extended.

NOTE 2 1x refresh rate (tREFW=32ms) is supported at all temperatures at or below 85°C Tcase. If MR4 OP[2:0] indicates a refresh rate of greater than 1x is supported, tREFW can be extended.

{173}------------------------------------------------

# **4.20 Self Refresh Operation**

# **4.20.1 Self Refresh Entry and Exit**

The Self Refresh command, [Figure 78](#page-173-0), can be used to retain data in the LPDDR4 SDRAM, the SDRAM retains data without external Refresh command. The device has a built-in timer to accommodate Self Refresh operation. The Self Refresh is entered by Self Refresh Entry Command defined by having CS High, CA0 Low, CA1 Low, CA2 Low; CA3 High; CA4 High, CA5 Valid (Valid that means it is Logic Level, High or Low) for the first rising edge and CS Low, CA0 Valid, CA1 Valid, CA2 Valid, CA3 Valid, CA4 Valid, CA5 Valid at the second rising edge of the clock. Self Refresh command is only allowed when read data burst is completed and SDRAM is idle state.

![](_page_173_Figure_4.jpeg)

**Figure 78 — Self Refresh Entry and Exit**

<span id="page-173-0"></span>During Self Refresh mode, external clock input is needed and all input pin of SDRAM are activated. SDRAM can accept the following commands, MRR-1, CAS-2, DES, SRX, MPC, MRW-1, and MRW-2 except PASR Bank/Segment and SR Abort setting.

LPDDR4 SDRAM can operate in Self Refresh in both the standard or elevated temperature ranges. SDRAM will also manage Self Refresh power consumption when the operating temperature changes, lower at low temperature and higher at high temperatures.

For proper Self Refresh operation, power supply pins (VDD1, VDD2 and VDDQ) must be at valid levels. However VDDQ may be turned off during Self Refresh with Power Down after tCKELCK(Max(5ns,5nCK)) is satisfied (Refer to Figure 73 about tCKELCK).

Prior to exiting Self Refresh with Power Down, VDDQ must be within specified limits. The minimum time that the SDRAM must remain in Self Refresh model is tSR,min. Once Self Refresh Exit is registered, only MRR-1, CAS-2, DES, MPC, MRW-1 and MRW-2 except PASR Bank/Segment and SR Abort setting are allowed until tXSR is satisfied.

The use of Self Refresh mode introduces the possibility that an internally timed refresh event can be missed when Self Refresh Exit is registered. Upon exit from Self Refresh, it is required that at least one REFRESH command (8 per bank or 1 all bank) is issued before entry into a subsequent Self Refresh.

This REFRESH command is not included in the count of regular refresh commands required by the tREFI interval, and does not modify the postponed or pulled-in refresh counts; the REFRESH command does count toward the maximum refreshes permitted within 2 X tREFI.