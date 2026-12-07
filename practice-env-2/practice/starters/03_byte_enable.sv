`timescale 1ns/1ps
// Byte-enabled register
// Original problem: https://hdlbits.01xz.net/wiki/Dff16e
// Read ../README.md for the contract and checks.
module top_module (
    input logic clk, resetn,
    input logic [1:0] byteena,
    input logic [15:0] d,
    output logic [15:0] q
);
    // TODO: implement the circuit. Outputs are intentionally undriven.
endmodule
