# Independent replication with base R. Run from the project root after rebuilding CSVs.
# All outcomes are in percentage points. Stated features are rounded to nine decimals.
options(warn = 2)
args <- commandArgs(trailingOnly=TRUE)
if (length(args) != 3 || !args[3] %in% c("own","transfer")) {
    stop("Usage: Rscript replicate.R archive_dir result_dir own|transfer")
}
y <- read.csv(file.path(args[1], "outcomes.csv"))
acct <- c("sales_growth", "eps_growth", "margin", "gap", "missing")
full <- c(acct, "prepared_net", "answer_shift", "answer_uncertainty", "analyst_negative")
one <- function(past, target, vars) {
    X <- as.matrix(past[vars])
    mu <- colMeans(X)
    sd0 <- sqrt(colMeans(sweep(X, 2, mu, "-")^2))
    standardize <- function(X) {
        Z <- sweep(sweep(X, 2, mu, "-"), 2, ifelse(sd0 < 1e-10, 1, sd0), "/")
        Z[, sd0 < 1e-10] <- 0
        cbind(1, pmin(pmax(Z, -3), 3))
    }
    X <- standardize(X)
    neutral <- c(1, rep(0, length(vars)))
    X <- rbind(X, neutral, neutral)
    label <- c(as.numeric(past$delta > 0), 1, 0)
    loss <- function(b) {
        z <- drop(X %*% b)
        sum(pmax(z, 0) + log1p(exp(-abs(z))) - label*z) + 6*sum(b[-1]^2)
    }
    gradient <- function(b) {
        drop(crossprod(X, plogis(X %*% b) - label)) + 12*c(0, b[-1])
    }
    opt <- optim(rep(0, ncol(X)), loss, gradient, method="BFGS",
                 control=list(maxit=1000, reltol=1e-14))
    stopifnot(opt$convergence == 0)
    plogis(drop(standardize(as.matrix(target[vars])) %*% opt$par))
}
for (folder in args[2]) {
    features <- read.csv(file.path(folder, "features.csv"))
    cases <- read.csv(file.path(folder, "forecasts.csv"))
    history <- merge(features, y, by=c("ticker","period"))
    history <- history[order(history$day),]
    diff <- c()
    for (i in seq_len(nrow(cases))) {
        r <- cases[i,]
        target <- subset(history, ticker == r$ticker & period == r$period)
        past <- subset(history, day < r$day & end < r$day)
        if (args[3] == "transfer") {
            pool <- split(subset(past, ticker != r$ticker), subset(past, ticker != r$ticker)$ticker)
            pool <- Filter(function(x) nrow(x) >= 12, pool)
            past <- do.call(rbind, lapply(pool, tail, n=12))
            stopifnot(length(pool) >= 2)
        } else {
            past <- subset(past, ticker == r$ticker)
        }
        stopifnot(nrow(target)==1, nrow(past)==r$n)
        diff <- c(diff, one(past,target,acct)-r$financial, one(past,target,full)-r$combined)
    }
    cat(sprintf("%s  %d forecasts  max absolute discrepancy %.3g\n", folder,nrow(cases),max(abs(diff))))
    stopifnot(max(abs(diff)) < 1e-5)
}
