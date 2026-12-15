package com.apiece.springboot_sns_sample.controller.dto;

import com.apiece.springboot_sns_sample.domain.recommend.PostAction;
import java.util.UUID;

public record PostActionRequest(UUID eventId, PostAction action, Long postId) {
}
