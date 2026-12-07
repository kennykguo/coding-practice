`timescale 1ns/1ps
// Byte FIFO, including non-power-of-two depth
// Contract: ../designs.md, exercise 10. Original local practice task.
module top_module #(parameter DEPTH = 3) (
    input logic clk, rst,
    input logic in_valid,
    output logic in_ready,
    input logic [7:0] in_data,
    output logic out_valid,
    input logic out_ready,
    output logic [7:0] out_data
);
    // TODO: implement the circuit. Outputs are intentionally undriven.
endmodule
