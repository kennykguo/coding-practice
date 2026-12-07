`timescale 1ns/1ps
// Two-stage elastic pipeline
// Contract: ../designs.md, exercise 09. Original local practice task.
module top_module (
    input logic clk, rst,
    input logic in_valid,
    output logic in_ready,
    input logic [7:0] in_data,
    input logic [3:0] in_tag,
    output logic out_valid,
    input logic out_ready,
    output logic [7:0] out_data,
    output logic [3:0] out_tag
);
    // TODO: implement the circuit. Outputs are intentionally undriven.
endmodule
