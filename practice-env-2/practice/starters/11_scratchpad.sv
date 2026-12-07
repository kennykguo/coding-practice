`timescale 1ns/1ps
// Single-outstanding scratchpad controller
// Contract: ../designs.md, exercise 11. Original local practice task.
module top_module (
    input logic clk, rst,
    input logic cmd_valid,
    output logic cmd_ready,
    input logic cmd_write,
    input logic [2:0] cmd_addr,
    input logic [7:0] cmd_data,
    output logic rsp_valid,
    input logic rsp_ready,
    output logic [7:0] rsp_data,
    output logic mem_en, mem_we,
    output logic [2:0] mem_addr,
    output logic [7:0] mem_wdata,
    input logic mem_rvalid,
    input logic [7:0] mem_rdata
);
    // TODO: implement the circuit. Outputs are intentionally undriven.
endmodule
