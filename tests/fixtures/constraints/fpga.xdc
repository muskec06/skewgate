## Fixture pin constraints for the fpga_pins board (dq swapped, led bank voltage, clk on a regular pin)
set_property PACKAGE_PIN A1 [get_ports {dq[0]}]
set_property PACKAGE_PIN A2 [get_ports {dq[1]}]
set_property IOSTANDARD SSTL15 [get_ports {dq[0] dq[1]}]
set_property -dict { PACKAGE_PIN B1 IOSTANDARD LVCMOS33 } [get_ports led]
set_property -dict { PACKAGE_PIN C1 IOSTANDARD LVCMOS18 } [get_ports clk]
set_property -dict { PACKAGE_PIN C2 IOSTANDARD LVCMOS18 } [get_ports clk2]
create_clock -period 10.000 -name clk [get_ports clk]
create_clock -period 5.000 -name clk2 [get_ports clk2]
