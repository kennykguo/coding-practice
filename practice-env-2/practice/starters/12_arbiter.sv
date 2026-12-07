`timescale 1ns/1ps
// Buffered round-robin stream merge
// Contract: ../designs.md, exercise 12. Original local practice task.
module top_module (
    input logic clk, rst,
    input logic in0_valid, in1_valid,
    output logic in0_ready, in1_ready,
    input logic [7:0] in0_data, in1_data,
    output logic out_valid,
    input logic out_ready,
    output logic [7:0] out_data,
    output logic out_source
);
    // TODO: implement the circuit. Outputs are intentionally undriven.
endmodule
