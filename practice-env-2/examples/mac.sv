`timescale 1ns/1ps
module mac (
    input logic clk, rst, in_valid,
    input logic signed [7:0] x, weight,
    input logic signed [19:0] acc_in,
    output logic out_valid,
    output logic signed [19:0] result
);
    // Full 8-by-8 product; 20-bit result wraps on overflow.
    logic signed [15:0] product;
    logic signed [19:0] product_extended;
    assign product = x * weight;
    assign product_extended = product;
    always_ff @(posedge clk) begin
        if (rst) begin
            out_valid <= 1'b0;
            result <= 20'd0;
        end else begin
            out_valid <= in_valid;
            if (in_valid) begin
                result <= acc_in + product_extended;
            end
        end
    end
endmodule
