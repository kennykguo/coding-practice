`timescale 1ns/1ps
module sync_ram (
    input logic clk, rst,
    input logic wr_en, rd_en,
    input logic [2:0] wr_addr, rd_addr,
    input logic [7:0] wr_data,
    output logic rd_valid,
    output logic [7:0] rd_data
);
    // Eight bytes; valid addresses are 0..7.
    // This model specifies old data on a read/write collision.
    logic [7:0] mem [0:7];
    always_ff @(posedge clk) begin
        if (rst) begin
            rd_valid <= 1'b0;
        end else begin
            rd_valid <= rd_en;
            if (rd_en) begin
                rd_data <= mem[rd_addr];
            end
            if (wr_en) begin
                mem[wr_addr] <= wr_data;
            end
        end
    end
endmodule
