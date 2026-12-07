`timescale 1ns/1ps
// Pipelined signed four-term dot product
// Contract: ../designs.md, exercise 13. Original local practice task.
module top_module #(parameter W = 8) (
    input logic clk, rst, in_valid,
    input logic signed [W-1:0] x0, x1, x2, x3,
    input logic signed [W-1:0] w0, w1, w2, w3,
    input logic [3:0] in_tag,
    output logic out_valid,
    output logic signed [2*W+1:0] result,
    output logic [3:0] out_tag
);
    // TODO: implement the circuit. Outputs are intentionally undriven.
endmodule
