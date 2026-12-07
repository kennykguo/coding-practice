`timescale 1ns/1ps
// Arithmetic shift register
// Original problem: https://hdlbits.01xz.net/wiki/Shift18
// Read ../README.md for the contract and checks.
module top_module (
    input logic clk, load, ena,
    input logic [1:0] amount,
    input logic [63:0] data,
    output logic [63:0] q
);
    // TODO: implement the circuit. Outputs are intentionally undriven.
endmodule
