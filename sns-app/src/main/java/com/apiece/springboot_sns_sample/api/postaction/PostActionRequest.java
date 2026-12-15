package com.apiece.springboot_sns_sample.api.postaction;

import com.apiece.springboot_sns_sample.domain.postaction.PostAction;
import java.util.UUID;

public record PostActionRequest(UUID eventId, PostAction action, Long postId) {
}
