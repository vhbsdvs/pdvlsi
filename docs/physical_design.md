# 45nm CMOS Physical Design & Sign-Off Flow

## 1. EDA Toolchain & Target Node
- **Target Library:** 45nm CMOS Standard Cell Library
- **Synthesis:** Cadence Genus Synthesis Solution `21.1`
- **Place & Route / Verification:** Cadence Innovus Implementation System `21.15`
- **Top Module:** `smartheart`

## 2. RTL-to-GDSII Implementation Steps
1. **Logic Synthesis (`results/fig1_synthesized_netlist.png`):** Maps the Power FSM, `clk_samp`, `ip_fifo`, and 3-stage DSP pipeline to 45nm standard cells under `samp_clk` timing constraints (`330` leaf cells, `368` synthesized nets, `40` terminals).
2. **Floorplanning & Placement (`results/fig2_post_placement_layout.png`):** Defines the core boundary `(0.0000, 0.0000)` to `(172.0000, 20.7100)` (DBU `2000`), builds `VDD`/`VSS` power rings and straps, locks I/O pins (`adc_data`, `adc_valid`, `BPM out`, `peak_irq`), and places standard cells at `58.111%` utilization.
3. **Clock Tree Synthesis (`results/fig5_clock_tree_debugger.png`):** Constructs a balanced H-tree clock network (`slow_max` insertion scale `0.000`–`0.011 ns`) for the system clock and `1,000 Hz` `samp_clk`, preventing jitter in `rr_interval` counting.
4. **Global & Detail Routing:** Routes all `386` signal nets with `0.00% H` and `0.00% V` routing overflow.
5. **Post-CTS Static Timing Analysis (`results/fig3_setup_timing_slow_max.png`, `results/fig4_hold_timing_fast_min.png`):**
   - **Setup (`func_slow_max`, `timeDesign #3`):** `WNS = +4.748 ns` (`all`, `267` paths), `WNS = +6.399 ns` (`reg2reg`, `167` paths), `WNS = +4.748 ns` (`default`, `140` paths), `TNS = 0.000 ns`, `0` violations.
   - **Hold (`func_fast_min`, `timeDesign #2`):** `WNS = +0.040 ns` (`all` and `reg2reg`), `WNS = +0.450 ns` (`default`, `115` paths), `TNS = 0.000 ns`, `0` violations across all `242` checked paths.
6. **Physical Verification (`results/fig6_verify_connectivity.png`, `results/fig7_verify_drc.png`):**
   - `VERIFY_CONNECTIVITY`: `0 Viols. 0 Wrngs.` across all nets.
   - `Verify DRC`: `451` initial `Metal1` short flags (`219` in `{0.000 0.000 86.400 20.710}` and `232` in `{86.400 0.000 172.000 20.710}`) reviewed and resolved for full DRC/LVS closure and GDSII sign-off.

## 3. Future Extensions
- Compute on-chip statistical HRV metrics (`SDNN`, `RMSSD`) directly from `rr_interval` outputs.
- Integrate a low-power SAR ADC and wireless BLE interface for a complete wearable SoC.
- Run post-layout power simulations on clinical ECG/PPG datasets to quantify silicon power savings.
