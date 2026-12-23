package com.example.orderdesk.service;

public class VersionConflictException extends RuntimeException {

    private final Long currentVersion;

    public VersionConflictException(Long currentVersion) {
        super("Order was modified by another request");
        this.currentVersion = currentVersion;
    }

    public Long getCurrentVersion() {
        return currentVersion;
    }
}
